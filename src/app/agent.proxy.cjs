const { createHash, randomUUID } = require("node:crypto");

const target = process.env.AGENT_SERVICE_URL || "http://agent_service:4096";
const route = /^\/api\/agent\/sessions(?:\/(ses_[a-zA-Z0-9]+)(\/message)?)?$/;

// OpenCode has a shared project history. Scope the web sessions to this browser
// and keep CLI sessions, tool results and provider details out of the web API.
function browserPrefix(req, res) {
  let key = req.headers.cookie?.match(
    /(?:^|; )docspace_chat=([a-f0-9-]{36})(?:;|$)/,
  )?.[1];
  if (!key) {
    key = randomUUID();
    res.setHeader(
      "Set-Cookie",
      `docspace_chat=${key}; HttpOnly; SameSite=Strict; Path=/api/agent; Max-Age=31536000`,
    );
  }
  return `[web-${createHash("sha256").update(key).digest("hex").slice(0, 32)}] `;
}

async function opencode(path, method = "GET", body) {
  const response = await fetch(target + "/session" + path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(method === "POST" ? 300000 : 15000),
  });
  if (!response.ok)
    throw new Error("OpenCode request failed", { cause: response.status });
  return response.json();
}

function message({ info, parts }) {
  const text = parts
    .filter((p) => p.type === "text" && !p.ignored && !p.synthetic)
    .map((p) => p.text)
    .join("\n\n");
  return { role: info.role, text, failed: Boolean(info.error) };
}

async function handle(req, res) {
  const match = route.exec(req.url);
  if (!match) return res.writeHead(404).end();
  const [, id, messages] = match;
  const prefix = browserPrefix(req, res);
  const summary = ({ id, title, time }) => ({
    id,
    title: title.slice(prefix.length),
    updated: time.updated,
  });
  const reply = (data) => res.end(JSON.stringify(data));
  if (!id && req.method === "GET") {
    const list = await opencode(
      "?roots=true&search=" + encodeURIComponent(prefix),
    );
    return reply(list.filter((s) => s.title.startsWith(prefix)).map(summary));
  }
  if (!id && req.method === "POST") {
    const session = await opencode("", "POST", {
      title: prefix,
      permission: [
        { permission: "*", pattern: "*", action: "deny" },
        { permission: "docspace_*", pattern: "*", action: "allow" },
        { permission: "skill", pattern: "*", action: "allow" },
      ],
    });
    return reply(summary(session));
  }
  if (!id) return res.writeHead(405).end();
  const session = await opencode("/" + id);
  if (!session.title.startsWith(prefix)) return res.writeHead(404).end();
  const status = await opencode("/status");
  const busy = Boolean(status[id] && status[id].type !== "idle");
  const path = `/${id}/message`;
  if (messages && req.method === "GET") {
    const history = await opencode(path);
    return reply({
      busy,
      messages: history
        .filter((m) => m.info.role === "user" || !m.info.summary)
        .map(message)
        .filter((m) => m.text || m.failed),
    });
  }
  if (busy) return res.writeHead(409).end();
  if (!messages && req.method === "DELETE") {
    return reply(await opencode("/" + id, "DELETE"));
  }
  if (messages && req.method === "POST") {
    let text = "";
    req.setEncoding("utf8");
    for await (const chunk of req) {
      text += chunk;
      if (text.length > 16000) return res.writeHead(413).end();
    }
    text = text.trim();
    if (!text) return res.writeHead(400).end();
    if (session.title === prefix) {
      await opencode("/" + id, "PATCH", {
        title: prefix + text.replace(/\s+/g, " ").slice(0, 80),
      });
    }
    const result = await opencode(path, "POST", {
      parts: [{ type: "text", text }],
    });
    return reply(message(result));
  }
  return res.writeHead(405).end();
}

// Only forward the chat operations above, never arbitrary OpenCode requests.
module.exports = {
  target,
  async bypass(req, res) {
    if (!res) return false;
    const origin = req.headers.origin;
    if (
      origin &&
      !["http://", "https://"].some(
        (protocol) => origin === protocol + req.headers.host,
      )
    )
      return false;
    res.setHeader("Cache-Control", "no-store");
    res.setHeader("Content-Type", "application/json");
    try {
      await handle(req, res);
    } catch (error) {
      res.writeHead(error.cause === 404 ? 404 : 502).end();
    }
    return req.url;
  },
};

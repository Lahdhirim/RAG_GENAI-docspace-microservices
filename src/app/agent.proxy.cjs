const { createHash, randomUUID } = require("node:crypto");

const { conversation, stream } = require("./agent.activity.cjs");

const target = process.env.AGENT_SERVICE_URL || "http://agent_service:4096";
const route =
  /^\/api\/agent\/sessions(?:\/(ses_[a-zA-Z0-9]+)(\/(?:message|events|abort|question\/(que_[a-zA-Z0-9]+)\/(reply|reject)))?)?$/;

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

async function request(path, method = "GET", body) {
  const response = await fetch(target + path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(method === "POST" ? 300000 : 15000),
  });
  if (!response.ok)
    throw new Error("OpenCode request failed", { cause: response.status });
  return response.status === 204 ? true : response.json();
}

function opencode(path, method, body) {
  return request("/session" + path, method, body);
}

// OpenCode lists questions for the whole project, including other browsers.
async function pendingQuestions(id) {
  const pending = await request("/question");
  return pending.filter((q) => q.sessionID === id);
}

async function readBody(req) {
  let text = "";
  req.setEncoding("utf8");
  for await (const chunk of req) {
    text += chunk;
    if (text.length > 16000) throw new Error("Body too large", { cause: 413 });
  }
  return text.trim();
}

async function handle(req, res) {
  const match = route.exec(req.url);
  if (!match) return res.writeHead(404).end();
  const [, id, action, requestID, decision] = match;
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
    });
    return reply(summary(session));
  }
  if (!id) return res.writeHead(405).end();
  const session = await opencode("/" + id);
  if (!session.title.startsWith(prefix)) return res.writeHead(404).end();
  if (action === "/events" && req.method === "GET")
    return stream(res, target, id, opencode, pendingQuestions);
  if (action === "/abort" && req.method === "POST")
    return reply(await opencode("/" + id + "/abort", "POST"));
  if (requestID && req.method === "POST") {
    const pending = (await pendingQuestions(id)).find(
      (q) => q.id === requestID,
    );
    if (!pending) return res.writeHead(404).end();
    if (decision === "reject") return reply(await request(action, "POST"));

    let answers;
    const body = await readBody(req);
    try {
      answers = JSON.parse(body)?.answers;
    } catch {
      return res.writeHead(400).end();
    }
    if (!Array.isArray(answers) || answers.length !== pending.questions.length)
      return res.writeHead(400).end();
    for (const [i, question] of pending.questions.entries()) {
      const row = answers[i];
      if (
        !Array.isArray(row) ||
        !row.length ||
        (!question.multiple && row.length > 1) ||
        row.some(
          (value) =>
            typeof value !== "string" ||
            !value.trim() ||
            (question.custom === false &&
              !question.options.some((o) => o.label === value)),
        )
      )
        return res.writeHead(400).end();
    }
    return reply(await request(action, "POST", { answers }));
  }
  const status = await opencode("/status");
  const busy = Boolean(status[id] && status[id].type !== "idle");
  const path = `/${id}/message`;
  if (action === "/message" && req.method === "GET") {
    const history = await opencode(path);
    return reply({ busy, messages: conversation(history) });
  }
  if (busy) return res.writeHead(409).end();
  if (!action && req.method === "DELETE") {
    return reply(await opencode("/" + id, "DELETE"));
  }
  if (action === "/message" && req.method === "POST") {
    const text = await readBody(req);
    if (!text) return res.writeHead(400).end();
    if (session.title === prefix) {
      await opencode("/" + id, "PATCH", {
        title: prefix + text.replace(/\s+/g, " ").slice(0, 80),
      });
    }
    await opencode("/" + id + "/prompt_async", "POST", {
      parts: [{ type: "text", text }],
    });
    return reply(true);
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
      if (!res.headersSent)
        res
          .writeHead([404, 413].includes(error.cause) ? error.cause : 502)
          .end();
    }
    return req.url;
  },
};

const { setTimeout: delay } = require("node:timers/promises");

const tools = {
  docspace_get_sql_schema: "MySQL schema",
  docspace_query_sql: "MySQL query",
  docspace_get_graph_schema: "Neo4j schema",
  docspace_query_graph: "Neo4j query",
  websearch: "Web search",
  webfetch: "Web page",
  skill: "Skill",
  question: "Question",
};

function step({ tool, state }) {
  const { status, input, time } = state;
  const label =
    tool === "skill" && typeof input.name === "string"
      ? "Skill · " + input.name
      : tools[tool] || tool;
  const query =
    ["docspace_query_sql", "docspace_query_graph"].includes(tool) &&
    typeof input.query === "string"
      ? input.query.slice(0, 4000)
      : undefined;
  const duration = time?.end ? time.end - time.start : undefined;
  if (tool === "question") {
    if (status === "running") return { label, status: "waiting for answer" };
    if (state.error?.includes("The user dismissed this question"))
      return { label, status: "dismissed", duration };
  }
  return { label, status, duration, query };
}

// OpenCode starts a new assistant message after each tool round.
function conversation(history) {
  const messages = [];
  for (const { info, parts } of history) {
    if (info.role === "assistant" && info.summary) continue;
    const text = parts
      .filter((p) => p.type === "text" && !p.ignored && !p.synthetic)
      .map((p) => p.text)
      .join("\n\n");
    if (info.role === "user") {
      if (text) messages.push({ role: "user", text });
      continue;
    }
    const steps = parts.filter((p) => p.type === "tool").map(step);
    if (!text && !steps.length && !info.error) continue;
    let answer = messages.at(-1);
    if (answer?.role !== "assistant") {
      answer = { role: "assistant", text: "", steps: [] };
      messages.push(answer);
    }
    if (text) answer.text += (answer.text ? "\n\n" : "") + text;
    answer.steps.push(...steps);
    if (info.error?.name === "MessageAbortedError") answer.stopped = true;
    else if (info.error) {
      const code = info.error.data?.statusCode;
      answer.error =
        info.error.name === "APIError" && Number.isInteger(code)
          ? "The model provider returned HTTP " + code + "."
          : info.error.name === "ProviderAuthError"
            ? "The model provider rejected the credentials."
            : "The agent could not complete its answer. Please try again.";
    }
  }
  return messages;
}

async function* events(body) {
  let buffer = "";
  for await (const chunk of body.pipeThrough(new TextDecoderStream())) {
    const lines = (buffer + chunk).split("\n");
    buffer = lines.pop();
    for (const line of lines) {
      if (line.startsWith("data:")) yield JSON.parse(line.slice(5));
    }
  }
}

// /event is project-wide. Only send the visible parts of this session's reply.
async function stream(res, target, id, opencode, pendingQuestions) {
  const controller = new AbortController();
  res.on("close", () => controller.abort());
  try {
    const response = await fetch(target + "/event", {
      signal: controller.signal,
    });
    if (!response.ok) throw new Error("OpenCode stream unavailable");
    res.writeHead(200, {
      "Content-Type": "text/event-stream",
      "X-Accel-Buffering": "no",
    });
    let previous;
    const send = (data) => {
      const json = JSON.stringify(data);
      if (json !== previous) res.write("data: " + json + "\n\n");
      previous = json;
    };

    // Subscribe before reading the current turn so a reload cannot miss a tool call.
    let status = (await opencode("/status"))[id];
    if (!status || status.type === "idle") {
      // prompt_async acknowledges the request before the session becomes busy.
      await delay(250);
      status = (await opencode("/status"))[id];
      if (!status || status.type === "idle") return send({ done: true });
    }
    const history = await opencode("/" + id + "/message");
    const start = history.findLastIndex((m) => m.info.role === "user");
    const user = history[start]?.info;
    const turn = new Map(history.slice(start + 1).map((m) => [m.info.id, m]));
    // A question can predate the SSE connection. Ignore abandoned requests from older turns.
    const pending = new Map();
    for (const q of await pendingQuestions(id)) {
      if (!q.tool || turn.has(q.tool.messageID)) pending.set(q.id, q.questions);
    }
    let waiting;
    const publish = () => {
      const [answer] = conversation(turn.values());
      const running = answer?.steps.find((s) =>
        ["pending", "running"].includes(s.status),
      );
      const activity =
        status.type === "retry"
          ? "Retrying · attempt " + status.attempt
          : running
            ? running.label + "…"
            : answer?.text
              ? "Writing reply…"
              : "Waiting for response…";
      const [requestID, questions] = pending.entries().next().value || [];
      send({
        answer,
        question: requestID ? { id: requestID, questions } : undefined,
        activity: requestID ? "Waiting for your answer" : waiting || activity,
        startedAt: user?.time?.created,
      });
    };
    publish();
    let lastText = 0;
    for await (const { type, properties } of events(response.body)) {
      if (type === "server.heartbeat") {
        res.write(": heartbeat\n\n");
        continue;
      }
      const { info, part, sessionID } = properties;
      if (
        type === "message.updated" &&
        info.sessionID === id &&
        info.role === "assistant" &&
        info.parentID === user?.id
      ) {
        turn.set(info.id, { info, parts: turn.get(info.id)?.parts || [] });
      } else if (type === "message.part.updated" && part.sessionID === id) {
        const message = turn.get(part.messageID);
        if (!message || !["text", "tool"].includes(part.type)) continue;
        const index = message.parts.findIndex((p) => p.id === part.id);
        if (index < 0) message.parts.push(part);
        else message.parts[index] = part;
        // Limit full reply snapshots during token bursts. Idle reloads the final text.
        if (part.type === "text") {
          if (part.ignored || part.synthetic || !part.text) continue;
          if (Date.now() - lastText < 75 && !part.time?.end) continue;
          lastText = Date.now();
        }
      } else if (sessionID === id && type === "question.asked") {
        pending.set(properties.id, properties.questions);
      } else if (
        sessionID === id &&
        (type === "question.replied" || type === "question.rejected")
      ) {
        pending.delete(properties.requestID);
      } else if (sessionID === id && type === "permission.asked") {
        waiting = "Waiting for permission…";
      } else if (sessionID === id && type === "permission.replied") {
        waiting = undefined;
      } else if (sessionID === id && type === "session.status") {
        status = properties.status;
        if (status.type === "idle") return send({ done: true });
      } else if (sessionID === id && type === "session.idle") {
        return send({ done: true });
      } else continue;
      publish();
    }
  } finally {
    controller.abort();
    if (res.headersSent) res.end();
  }
}

module.exports = { conversation, stream };

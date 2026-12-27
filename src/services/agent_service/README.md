# Agent service

The AI agent answers questions about your documents. It can compare passages, follow relationships in Neo4j and check which files have finished processing.

OpenCode runs on port `4096` and sends model requests to OpenRouter. It starts a Python MCP server in the same container and talks to it over standard input and output.

## Where answers come from

| Source | What the agent can check | MCP tools |
| --- | --- | --- |
| MySQL | File metadata, parsing jobs and ingestion status | `get_sql_schema`, `query_sql` |
| Neo4j | Entities and their relationships | `get_graph_schema`, `query_graph` |
| [Graph API](../graph_rag_service/README.md) | Passages matching a short phrase | `search_cognee` |

The agent writes Cypher and queries Neo4j directly over Bolt. It can then check a relationship against the passages Cognee finds through `GET /search`. For public facts, it can also search the web and cite its sources.

SQL queries run in read-only transactions. Each MCP process shares a pool of 10 MySQL connections across its requests. Change `agent.mysql.pool_size` in [config/local.yaml](../../../config/local.yaml) to adjust it, then rebuild the agent.

## Run locally

Follow the [project setup](../../../README.md#running-the-project-locally-with-docker-compose) to configure `.env`. Set `AGENT_MODEL` to an OpenRouter model ID such as `openrouter/openai/gpt-5.4-mini` and `AGENT_MODEL_API_KEY` to your OpenRouter key.

From the repository root, start the stack and check the MCP connection.

```sh
docker compose up -d --build
docker compose exec agent_service opencode mcp list
```

Look for `docspace connected`. Open [AI agent](http://localhost:4200/agent) and start a session. Once your files are ingested, try asking “Where do these two reports disagree? Cite the relevant passages.”

The [web proxy](../../app/agent.proxy.cjs) uses a cookie to identify your browser's sessions. OpenCode stores them in the `opencode_data` volume.

## Known limitations

- Port `4096` is published without authentication. The browser cookie only separates sessions in the web app.
- The agent connects to MySQL as `root`. SQL is limited by read-only transactions, not by database privileges.

## Change the agent

- [AGENTS.md](opencode/AGENTS.md) describes the sources, schemas and citation rules.
- [Business analysis](opencode/.opencode/skills/business-analysis/SKILL.md) explains how to check claims against the evidence.
- [opencode.json](opencode/opencode.json) configures the model, provider and MCP server.
- [server.py](mcp_server/server.py) registers the five tools.

After editing these files, rebuild just the agent while the rest of the stack is running.

```sh
docker compose up -d --build --no-deps agent_service
```

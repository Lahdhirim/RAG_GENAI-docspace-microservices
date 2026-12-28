# Agent service (OpenCode)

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

## Change the agent

- [AGENTS.md](opencode/AGENTS.md) describes the sources, schemas and citation rules.
- [Business analysis](opencode/.opencode/skills/business-analysis/SKILL.md) explains how to check claims against the evidence.
- [opencode.json](opencode/opencode.json) configures the model, provider and MCP server.
- [server.py](mcp_server/server.py) registers the five tools.

After editing these files, rebuild just the agent while the rest of the stack is running.

```sh
docker compose up -d --build --no-deps agent_service
```

## Known limitations

- Port `4096` is published without authentication.
- The agent connects to MySQL as `root`. SQL is limited by read-only transactions, not by database privileges.

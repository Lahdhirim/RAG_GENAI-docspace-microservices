# Docspace web app

Open [Docspace](http://localhost:4200) after starting the [local stack](../../README.md#running-the-project-locally-with-docker-compose). To add a PDF, drop it into `data/bronze/` or one of its subfolders. The app reads files from there.

| Page | What you can do |
| --- | --- |
| [Documents](http://localhost:4200/documents) | Search files, check parsing and ingestion status, and preview the PDF or Markdown. |
| [Parsing](http://localhost:4200/parsing) | Check how long a job took and why it failed. |
| [Graph jobs](http://localhost:4200/graph-jobs) | Compare a batch's status with the status of each document in it. |
| [Graph](http://localhost:4200/graph) | View the knowledge graph and download an interactive HTML copy. |
| [AI agent](http://localhost:4200/agent) | Start, switch or delete chat sessions. Expand **Activity** to see tool calls or select **Stop** to interrupt a reply. |

**Refresh graph** builds a snapshot on demand. You can leave the page and come back to it. Refresh again after ingesting files or reloading the browser tab. **Download graph** saves the current snapshot as `docspace-graph.html`.

OpenCode stores the conversations. A cookie links them to your browser profile. Clearing it hides those sessions from the app.

## Known limitations

- There is no upload button or sign-in.
- Document and job lists don't refresh automatically.

## Where requests go

The Angular development server uses [proxy.conf.cjs](proxy.conf.cjs) and [agent.proxy.cjs](agent.proxy.cjs) to forward requests.

| Request | Docker Compose destination |
| --- | --- |
| Documents, previews and both job lists | `doc-manager-api:8000` |
| `POST /visualize_graph` | `graph_api:8002` |
| `/api/agent/sessions` and its subroutes | `agent_service:4096` |

Both job lists show the last status recorded by the [Document Manager](../services/doc_manager_service/README.md). The AKS manifests cover the web app, Document Manager and parser. Use Compose for graph visualization and chat.

## Frontend development

I built the Angular interface with OpenAI Codex so I could focus on the Python services and infrastructure.

With Node.js 22 installed, run these commands from `src/app`.

```sh
npm ci
npm test
npm run build
```

`npm start` serves the UI on port 4200. The proxy uses Docker service names, so the easiest way to test with the backends is to rebuild the app from the repository root while the rest of the stack is running.

```sh
docker compose up -d --build --no-deps web_app
```

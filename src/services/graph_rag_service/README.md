# Graph RAG service

Cognee turns parsed documents into a knowledge graph in Neo4j. The Graph API also lets the [agent](../agent_service/README.md) find relevant passages and the [web app](../../app/README.md) display the graph.

## How a document reaches Neo4j

1. The [Document Manager](../doc_manager_service/README.md) sends a batch of Markdown file paths to `POST /submit`. The local default is up to 25 files.
2. `graph_api` checks each path and queues the batch in `graph_rag_jobs` on Redis database `1`. Missing files get a `NOT_FOUND` status. If every file is missing, the API returns `FAILED` without queuing a job.
3. `graph_worker` calls `cognee.remember()` once for the available files. Cognee adds them to the `docspace` dataset and writes entities and relationships to Neo4j.
4. The Document Manager checks the job status, then confirms each file exists in the dataset before marking it as ingested in MySQL.

The API and worker share the `cognee-data` volume and the `./data` folder. Neo4j stores its graph in `neo4j-data`.

## Run locally

Copy [`.env.example`](../../../.env.example) to `.env` if needed. Set `LLM_API_KEY`, `EMBEDDING_API_KEY` and `GRAPH_DATABASE_PASSWORD`. The example uses OpenRouter for extraction and embeddings and connects to Neo4j at `bolt://neo4j:7687`.

From the repository root, run

```sh
docker compose up -d --build graph_api graph_worker
```

This also starts Redis and Neo4j. Start the [full stack](../../../README.md#running-the-project-locally-with-docker-compose) to process new files automatically.

Open the [API docs](http://localhost:8002/docs) or [Neo4j Browser](http://localhost:7474).

## Search and inspect the graph

To search the ingested passages, try a short phrase in the language of your documents.

```sh
curl -G http://localhost:8002/search --data-urlencode "text=payment terms" -d "top_k=5"
```

| Endpoint | What it does |
| --- | --- |
| `GET /search` | Finds similar text passages. Returns up to 10 by default. |
| `GET /query` | Sends a natural language question to Cognee. The agent uses its own Cypher queries instead. |
| `POST /visualize_graph` | Generates interactive HTML on demand. Returns `204` if the dataset does not exist yet. |
| `GET /job_status/{job_id}` | Reads batch status, document statuses and timings from Redis. |
| `GET /check_document/{document_path}` | Checks whether the parsed file is in the dataset. |
| `GET /health` | Checks that the API is responding. |

## Known limitations

- A job times out after 10 minutes.
- If ingestion fails, every queued document in the batch is marked as failed.
- There is no endpoint to delete a document from the graph.
- The API has no authentication.

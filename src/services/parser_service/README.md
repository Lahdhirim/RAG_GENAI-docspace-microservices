# PDF parser

The [API](app.py) queues a file path in Redis. Three [RQ workers](worker.py) share the `parsing_jobs` queue. The first free worker runs [Docling](components/parse.py) with `qwen/qwen3-vl-8b-instruct` through OpenRouter.

For `bronze/reports/annual.pdf`, the worker writes `silver/reports/annual.md` and returns the Markdown and its path through Redis. [Document Manager](../doc_manager_service/README.md) saves both in MySQL.

## API

[Local API docs](http://localhost:8001/docs) · [Compose setup](../../../README.md#run-locally-with-docker-compose)

Document Manager calls `POST /submit` with a path relative to `bronze/`. The PDF must already exist on the shared volume.

```json
{
  "document_id": "example-id",
  "relative_path": "reports/annual.pdf",
  "filename": "annual"
}
```

Check the response body even on HTTP 200. A successful submission returns `QUEUED` and a `job_id`. A missing file returns `FAILED` and an `error`.

Use `GET /job_status/{job_id}` to check progress. A completed job includes `content` and `silver_relative_path`, which holds the full path inside the container.

## Troubleshooting

From the repository root, run `docker compose logs -f parsing_api parsing_worker`. On AKS, run `kubectl -n docspace logs -l app=parser-worker --prefix`.

- **Queued** — Check that the API and workers use the same Redis instance. Compose uses `redis:6379`. AKS uses TLS on port 10000 and the [redis-access-key](../../../k8s/secretproviderclasses/redis-access-token.yaml) secret.
- **Failed** — Check the worker's `PARSING_MODEL_API_KEY` and the 10-minute job timeout. On AKS the key comes from [parsing-model-api-key](../../../k8s/secretproviderclasses/parsing-model.yaml) in Key Vault.

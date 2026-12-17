# Document Manager

The [API](app.py) serves the web app. Every 20 seconds, the [worker](worker.py) scans `bronze/` recursively, checks active jobs with the [parser](../parser_service/README.md) and submits new files. It keeps document metadata and job history in MySQL.

Keep `bronze/` in place, even when empty. A missing folder interrupts the scan and delays job updates. The scanner picks up every file, so keep only PDFs there.

## API

[Local API docs](http://localhost:8000/docs) · [Compose setup](../../../README.md#run-locally-with-docker-compose)

| Request | Returns |
| --- | --- |
| `GET /documents` | Document metadata, including files marked as missing |
| `GET /parsing_statuses` | Job status, timings and errors |
| `GET /documents/{id}/preview` | Original PDF |
| `GET /documents/{id}/preview?kind=markdown` | Markdown from the latest completed job |

Append `&job_id=...` to select a specific Markdown result. Previews read files from shared storage and have a 50 MiB limit.

## Retry a failed PDF

The [scanner](components/scanner.py) identifies a file by its path and contents. Restoring the same PDF at the same path keeps its history and won't trigger a retry.

After fixing the error, copy the file to a new path such as `bronze/retry/annual.pdf`. This creates a separate record and writes the result to `silver/retry/annual.md`.

## Troubleshooting

- **Compose** — Run `docker compose logs -f doc_manager_worker doc-manager-api` from the repository root. For [phpMyAdmin](http://localhost:8080), use server `db`, user `root` and the password from `.env`.
- **AKS** — Run `kubectl -n docspace logs deployment/doc-manager-worker`. Check the MySQL settings in the [ConfigMap](../../../k8s/configmap.yaml) and the [mysql-admin-password](../../../k8s/secretproviderclasses/sql-password.yaml) secret in Key Vault.

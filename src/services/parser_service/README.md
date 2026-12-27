# Parser

The parser turns PDFs into Markdown and keeps the original folder structure. For example, `data/bronze/reports/example.pdf` becomes `data/silver/reports/example.md`.

## How it works

1. The [Document Manager](../doc_manager_service/README.md) sends a file path to `parsing_api`.
2. The API checks that the file exists and adds a job to the `parsing_jobs` queue in Redis.
3. One of the three `parsing_worker` replicas converts the PDF with Docling and saves the Markdown.
4. The Document Manager polls the API and stores the result in MySQL.

Only the workers install Docling. Conversion sends page images to `qwen/qwen3-vl-8b-instruct` through OpenRouter, even when you run Docspace locally.

## Run the parser on its own

Set `PARSING_MODEL_API_KEY` in the root `.env` file. The API and workers share `./data` and use Redis database `0` by default. See the `parser` section in [config/local.yaml](../../../config/local.yaml).

From the repository root, start the parser and Redis.

```sh
docker compose up -d --build parsing_api parsing_worker
```

## Try a job

In the [full stack](../../../README.md#running-the-project-locally-with-docker-compose), adding a file to `data/bronze/` is enough. For a standalone test, put a PDF at `data/bronze/reports/example.pdf` and open [Swagger UI](http://localhost:8001/docs).

Send this body to `POST /submit`. The path is relative to `data/bronze/`.

```json
{
  "document_id": "example-001",
  "relative_path": "reports/example.pdf",
  "filename": "example"
}
```

A successful submission returns `QUEUED` and a `job_id`. Use `GET /job_status/{job_id}` to follow the job.

- `RUNNING` means a worker has picked up the file.
- `COMPLETED` includes the Markdown in `content` and its path in `silver_relative_path`.
- `FAILED` includes an `error`. Check this field if the file is missing or conversion fails.
- `NOT_FOUND` means Redis no longer has the job or the ID is unknown.

A direct API submission bypasses the Document Manager, so it won't create a job record in MySQL.

## Known limitations

- A job times out after 10 minutes.
- Workers need to reach OpenRouter, both at startup and during conversion.
- The API has no authentication.

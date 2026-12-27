# Document Manager

The Document Manager tracks files from the first scan to graph ingestion. The web app uses its API to list documents, preview files and show job history.

## How it works

Docker Compose runs two processes from the same image.

- `doc-manager-api` creates the MySQL tables at startup and serves the API on port `8000`.
- `doc_manager_worker` runs a cycle every 20 seconds. It scans `data/bronze/`, checks existing jobs and submits work to the [parser](../parser_service/README.md) and [graph service](../graph_rag_service/README.md).

The document ID depends on the relative path and the file's content hash. Moving a file or changing its contents creates a new ID. Removing a file sets `is_present` to false and keeps its history. Restoring the same file at the same path marks it present again.

## What MySQL stores

| Table | Contents |
| --- | --- |
| `documents` | File metadata, availability, submission errors and processing flags |
| `parsing_jobs` | Parsing status, timings, errors, Markdown content and output path |
| `graph_jobs` | One row per document in a batch, with a shared job ID and individual document status |

`is_parsed` becomes true when a completed parsing job has both Markdown content and an output path. For a completed graph job, the worker checks each file against the Cognee dataset before setting `is_ingested` to true.

## When does ingestion start?

The worker selects the oldest eligible documents first. By default, it sends up to 25 at a time and waits while another graph job is queued or running.

A full batch can start while parsing continues. A smaller batch waits until no parsing jobs are queued or running and no eligible files are waiting for parsing.

Change `document_manager.graph_ingestion_batch_size` in [config/local.yaml](../../../config/local.yaml) to adjust the batch size. The file is copied into the image, so rebuild afterwards.

```sh
docker compose up -d --build doc-manager-api doc_manager_worker
```

## Local API

Try the endpoints in [Swagger UI](http://localhost:8000/docs).

| GET endpoint | Response |
| --- | --- |
| `/health` | API status |
| `/documents` | All tracked documents, including missing files |
| `/parsing_statuses` | Parsing jobs with filenames |
| `/graph_statuses` | Graph jobs with filenames |
| `/documents/{document_id}/preview` | Original PDF |
| `/documents/{document_id}/preview?kind=markdown` | Markdown from the latest completed job |

Add `&job_id=...` to the Markdown URL to preview a specific parsing result. The preview limit is 50 MiB per file.

## Known limitations

- Failed submissions and failed jobs are not retried automatically.
- Removing or changing a file does not delete its earlier content from the knowledge graph.
- The API has no authentication.

---
name: pipeline-status
description: Check document processing, explain missing graph results, or count failed parses and ingestion batches in MySQL.
---

1. Resolve the file in `documents` by ID or path. Check `is_present` even for absent files. If names collide, show the matching paths.
2. Check `parsing_submission_status` and `graph_submission_status`. For a failed submission, read the matching `*_submission_error`. A submission can fail before a job exists.
3. For each stage in question, filter jobs by `document_id = documents.id`. Inspect the latest attempt by `submitted_at DESC, job_id DESC`. Compare its status with the document flags.

| Stage | Job fields | Confirmed result |
| --- | --- | --- |
| Parsing | `parsing_jobs.status`, `error`, `silver_relative_path` | `documents.is_parsed` |
| Graph | `graph_jobs.job_status` for the batch, `document_status` for this file, `error` | `documents.is_ingested` after the manager checks Cognee |

A completed batch with `is_ingested = 0` means ingestion is still unconfirmed.
Report `UNKNOWN` or `NOT_FOUND` as recorded. Neither proves the file was deleted.
Summarize errors without exposing stack traces or credentials.

For totals, count files in `documents`. Count graph batches with
`COUNT(DISTINCT job_id)` and affected files with `COUNT(DISTINCT document_id)`.
Avoid joining both job histories together, which can multiply rows.

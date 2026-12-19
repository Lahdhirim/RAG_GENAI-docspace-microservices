---
name: sql-analysis
description: Use MySQL to answer questions about files, duplicates, parsing jobs and graph ingestion status.
---

Use `query_sql` with one SELECT. Check column names and foreign keys with
`get_sql_schema` if needed. Use the three table names without a database prefix.

- For current inventory, count rows in `documents` where `is_present = 1`.
- For copies, group current files by `content_hash` and use `HAVING COUNT(*) > 1`.
- For a specific file, resolve its path and ID before checking jobs. If submission failed, look at the submission error first.
- For ingestion, distinguish the batch status, the file's status in that batch and confirmed ingestion. Joining both job tables can multiply rows.

Example — how many current files have been parsed but still lack confirmed ingestion?

```sql
SELECT COUNT(*) AS awaiting_confirmation
FROM documents
WHERE is_present = 1 AND is_parsed = 1 AND is_ingested = 0
```

This count can include queued, running and failed jobs. Check their statuses before explaining the cause.
Return up to 100 detail rows per query. Use aggregates for totals and leave parsed content out.

# Parser

The parser turns PDFs into Markdown and keeps the original folder structure. For example, `data/bronze/reports/example.pdf` becomes `data/silver/reports/example.md`.

## How it works

1. The [Document Manager](../doc_manager_service/README.md) sends a file path to `parsing_api`.
2. The API checks that the file exists and adds a job to the `parsing_jobs` queue in Redis.
3. One of the three `parsing_worker` replicas converts the PDF with Docling and saves the Markdown.
4. The Document Manager polls the API and stores the result in MySQL.

Only the workers install Docling. Conversion sends page images to `qwen/qwen3-vl-8b-instruct` through OpenRouter, even when you run Docspace locally.

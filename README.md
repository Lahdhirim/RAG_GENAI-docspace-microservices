# Docspace: Document Management Platform (Under Construction 🚧)
Docspace is a document management platform built with Python, Angular, and Docker. Its independent microservices synchronize documents, convert PDFs into Markdown, and build Neo4j knowledge graphs with Cognee, enabling document previews and GraphRAG question answering.

The idea is simple: upload and manage documents, automatically parse their content, and make the extracted information available for search, preview, and question answering through a web interface. The backend is built with Python and FastAPI, while Docker and Kubernetes are used to manage the different services and scale the parsing workers.
 
## Document Manager Service (MySQL and APScheduler)
The Document Manager is responsible for keeping track of documents and their processing status.

It uses FastAPI to expose the API endpoints, MySQL to store document metadata and parsing jobs, and APScheduler to run background tasks.
The scheduler periodically scans the document directory, detects new or missing files, submits documents for parsing, and updates their status in the database.

## SQL DB Service
MySQL stores information about documents and their parsing jobs, including processing status, execution times, errors, and extracted content.

### Optional : phpMyAdmin
For development and debugging, phpMyAdmin provides a simple way to inspect the database without writing SQL queries manually.

<div style="text-align: center;">
    <img src="assets/phpAdmin.png" alt="CV" width="950", height="550"/>
</div>

## Parsing Service (Docling, OpenRouter and Redis Queue)

The Parsing Service handles the actual document processing.
It uses Docling to convert PDF documents into structured Markdown, with a vision-language model accessed through OpenRouter.
Parsing jobs are managed using Redis Queue (RQ), allowing the API to submit jobs without waiting for the parsing process to finish.

The service is split into two components:

- **Parsing API**: receives parsing requests, adds jobs to Redis, and exposes their status.
- **Parsing Workers**: consume jobs from the queue, process documents, and save the extracted Markdown content.

Since document parsing can be relatively expensive, the workers are designed to run as multiple replicas using Kubernetes.
This separation also keeps the API lightweight, while the heavier Docling dependencies are only installed in the workers.

<div style="text-align: center;">
    <img src="assets/parsing_jobs.png" alt="CV" width="950", height="550"/>
</div>

## Graph-RAG Service (Cognee, OpenRouter, Neo4j)
Available soon. This service will leverage Cognee and OpenRouter for processing, and Neo4j for graph-based storage and retrieval of document relationships.

### Interactive Graph-RAG
<div style="text-align: center;">
    <img src="assets/graph.png" alt="CV" width="950", height="550"/>
</div>

Available at the following URL: [Interactive Graph](https://lahdhirim.github.io/RAG_GENAI-docspace-microservices/graph.html)

## AI-Agents Service
Available soon. This service will leverage AI agents to automate workflows, interact with the document management system, and perform tasks based on user instructions.

## Frontend Application (Codex)
The frontend is an Angular and TypeScript application designed to provide a modern interface for document management.

This application is entirely developed by **OpenAI Codex**, allowing me to focus on the Python backend and infrastructure while leveraging AI-assisted development for the frontend.

Codex was given the following instructions:
- Build a modern and responsive Angular application.
- Integrate the existing FastAPI endpoints.
- Keep all frontend code strictly within the app/ directory.
- Do not modify the backend, Docker configuration, or other services.
- Submit all frontend changes through a dedicated GitHub Pull Request for review.

<div style="text-align: center;">
    <img src="assets/web_app.png" alt="CV" width="950", height="550"/>
</div>

## Installation

### Requirements
The project is designed to run locally with Docker Desktop.

Requirements are:
- Git
- Docker Desktop with Docker Compose.
- (Optional) Kubernetes, enabled directly through Docker Desktop:

<div align="center">
  <img src="assets/k8s_docker.png" alt="Kubernetes configuration in Docker Desktop" width="950"/>
</div>

### Running the Project (Locally with Docker Compose)
1. **Clone the repository:**

   ```bash
   git clone https://github.com/Lahdhirim/RAG_GENAI-docspace-microservices.git docspace
   cd docspace
   ```

2. **Add your PDF documents to `data/bronze/`.**

   You can use any folder structure. The document manager scans subdirectories automatically.

   ```text
   data/bronze/
   ├── reports/
   │   └── annual-report.pdf
   └── research/
       └── paper.pdf
   ```

3. **Create a `.env` file using `.env.example` as a template.**

   Fill in the required values, including your VLM API key under `PARSING_MODEL_API_KEY`.

   The current implementation uses **OpenRouter**. Support for other providers exposing an OpenAI-compatible API is planned.

4. **Build and start the application:**

   ```bash
   docker compose up --build -d
   ```

   The initial build and startup typically take around **three minutes**, depending on your machine, internet connection and Docker cache.

5. **Open the application at http://localhost:4200.**

#### Runtime Configuration

The Python services read their connections and data directory from environment variables. Docker Compose supplies container defaults, so existing `.env` files with only the original three required values still work. `.env.example` lists the explicit Compose settings.

| Variable | Compose default | Purpose |
| --- | --- | --- |
| `MYSQL_HOST` | `db` | MySQL server used by Document Manager. |
| `MYSQL_PORT` | `3306` | MySQL port. |
| `MYSQL_USER` | `root` | Application database user. |
| `MYSQL_PASSWORD` | Falls back to `MYSQL_ROOT_PASSWORD` when unset | Application database password. |
| `MYSQL_DATABASE` | Required | Application database name. |
| `MYSQL_SSL_CA` | Unset | CA certificate file for verified TLS connections. |
| `REDIS_URL` | `redis://redis:6379/0` | Redis connection shared by the parsing API and RQ workers. |
| `PARSER_SERVICE_URL` | `http://parsing_api:8001` | Parser API address used by Document Manager. |
| `DATA_DIR` | `/app/data` | Container directory containing `bronze/` and `silver/`. |

Compose mounts `./data` at `DATA_DIR` in every backend container. If you change it, use an absolute container path and the same value for all services. Keep this path stable after parsing: existing jobs store absolute Markdown paths, so moving them requires updating their stored paths. `ENV` no longer selects backend hosts or paths; the current Angular development proxy still uses it.

When running Python services directly on the host, use `MYSQL_HOST=localhost`, `REDIS_URL=redis://localhost:6379/0`, `PARSER_SERVICE_URL=http://127.0.0.1:8001`, and `DATA_DIR=data`. These are also the Python defaults when the variables are unset. Configure them in your environment or `.env` before starting the services.

For a remote MySQL server, configure the application user's credentials and set `MYSQL_SSL_CA` to a CA certificate file available inside the service container. This enables certificate and hostname verification. `MYSQL_ROOT_PASSWORD` initializes the local Compose database; `MYSQL_PASSWORD` is only used by the application's connection. Setting `MYSQL_USER` and `MYSQL_PASSWORD` does not create the user; create it and grant its database permissions separately. For Compose, mount the CA file into both Document Manager containers before using `MYSQL_SSL_CA`.

Use a `rediss://` URL with certificate verification for a TLS-enabled Redis server. URL-encode special characters in Redis credentials. The worker now starts through `parser_service/worker.py`, which reads the same `REDIS_URL` as the API.

This configuration prepares remote connections; Azure resources and Foundry support are separate deployment steps. The current parser still uses OpenRouter.

#### Persistent Data

Original documents and generated Markdown files are stored in your local `data/` directory. Database and Redis data are stored in persistent Docker volumes.

To stop the application while preserving your data:

```bash
docker compose down
```

To start it again in a later session:

```bash
docker compose up -d
```

Previously completed parsing results remain available, so unchanged documents do not need to be parsed again.

> **Warning:** `docker compose down -v` deletes the named volumes, including the database and Redis data. Your local `data/` directory remains intact, but losing the database records can cause documents to be parsed again.

### Running the Project (Kubernetes Clusters)
Available soon. Instructions for deploying the project on Kubernetes clusters will be provided here. This will include setting up the necessary Kubernetes resources, configuring persistent storage, and managing the application lifecycle within a cluster environment.


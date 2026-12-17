# Docspace

Drop a PDF into `bronze/`. Docspace converts it to Markdown and keeps the same folder structure in `silver/`.

```text
bronze/reports/annual.pdf → silver/reports/annual.md
```

- [Web app](src/app/README.md) lets you preview files and [track jobs](assets/parsing_jobs.png).
- [Document Manager](src/services/doc_manager_service/README.md) scans folders every 20 seconds and tracks documents and jobs in MySQL.
- [Parser](src/services/parser_service/README.md) runs three workers on one Redis queue. Each PDF goes to one worker.

## Run locally with Docker Compose

You'll need Git, Docker Compose v2 and an [OpenRouter API key](https://openrouter.ai/keys).

```sh
git clone https://github.com/Lahdhirim/RAG_GENAI-docspace-microservices.git docspace
cd docspace
cp .env.example .env
```

Set `MYSQL_DATABASE` and `MYSQL_ROOT_PASSWORD` in `.env`. Put your OpenRouter key in `PARSING_MODEL_API_KEY`.

**Check [data/bronze](data/bronze) before starting.** A fresh database triggers parsing of the sample PDFs too. Even locally, Docling sends pages to OpenRouter and you may incur charges.

```sh
docker compose up --build -d
```

Copy your PDFs into `data/bronze/`. Refresh [Documents](http://localhost:4200/documents) after the next scan and check [Parsing](http://localhost:4200/parsing) for progress. Results land in `data/silver/`.

Stop with `docker compose down` and restart with `docker compose up -d`. Adding `-v` to `down` deletes the MySQL and Redis volumes and can trigger another round of parsing.

## Deploy to Azure Kubernetes Service

The [workflow](.github/workflows/deploy.yml) assumes AKS, Azure Container Registry, MySQL, Azure Managed Redis, Azure Files and Key Vault already exist.

1. Check the resource names in the [workflows](.github/workflows), [ConfigMap](k8s/configmap.yaml) and [Azure Files volume](k8s/storage/documents-pv.yaml). Create `bronze/` in the `documents` share.
2. Connect the [service accounts](k8s/serviceaccounts) to Key Vault through Workload Identity and the [Secrets Store CSI driver](k8s/secretproviderclasses).
3. Set the GitHub Actions secrets below. Run **Docspace CI/CD** on `main` for a full deployment. Pushes to `main` deploy the affected services.

| Purpose | GitHub Actions secrets |
| --- | --- |
| Azure OIDC | `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID` |
| Workload identities | `DOC_MANAGER_CLIENT_ID`, `PARSING_API_CLIENT_ID`, `PARSING_WORKER_CLIENT_ID` |
| Docker Hub | `DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN` |
| Web access | `ALLOWED_IP` in CIDR notation |

```sh
kubectl -n docspace get pods
kubectl -n docspace get service web-app
```

Open `http://<EXTERNAL-IP>` from the allowed network. Add PDFs to `bronze/` on Azure Files. The backend mounts the share at `/app/data`.

[Local config](config/local.yaml) · [Azure config](config/azure.yaml) · [Separate graph demo](https://lahdhirim.github.io/RAG_GENAI-docspace-microservices/graph.html)

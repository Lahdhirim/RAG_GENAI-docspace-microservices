# Parsing workers

## Local Docker Compose

Follow the [local setup](../../../README.md#running-the-project-locally-with-docker-compose). Compose starts three workers with the OpenRouter key from `.env`, the local Redis service and the `./data` directory.

## Azure Kubernetes Service

The [worker workflow](../../../.github/workflows/parsing-worker.yml) builds the same `Dockerfile.worker` and deploys three replicas to the `docspace` namespace. The workers use the same Redis queue and Azure Files volume as the parsing API.

Before deploying to the existing cluster, configure the following resources.

1. Store the OpenRouter key as `parsing-model-api-key` in `kv-docspace-dev01`.
2. Federate a managed identity with the AKS OIDC issuer and subject `system:serviceaccount:docspace:parsing-worker`. Grant it read access to that secret and set the GitHub Actions secret `PARSING_WORKER_CLIENT_ID` to its client ID. The Key Vault CSI driver supplies `PARSING_MODEL_API_KEY` to each worker.
3. Allow the workers to reach Redis over TLS and `openrouter.ai` over HTTPS.

The API and workers use the existing Redis endpoint on port 10000 by default. For access key authentication, supply a Kubernetes Secret named `parsing-redis` in `docspace` with a `REDIS_URL` key. Use a URL of the form `rediss://:<percent-encoded-key>@<host>:10000/0`. Keep credentials out of the ConfigMap. The current Redis client does not acquire Microsoft Entra tokens.

Pushes to `dev` run **Docspace CI/CD** for the changed services. For the first deployment, use that workflow so the shared ConfigMap and both parser images are updated together. After a secret rotation, restart the affected deployments to reload their environment variables.

```sh
kubectl -n docspace get pods -l app=parsing-worker
kubectl -n docspace logs -l app=parsing-worker --prefix --tail=20
```

Check that all three workers are listening on `parsing_jobs`. Add a PDF under `bronze/` on the documents share and check for the matching Markdown file under `silver/`.

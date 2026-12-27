# Docspace

Add PDFs to a folder, read the extracted Markdown and ask questions about your files. Docspace shows the processing history for each document and lets you explore connections between people, organizations and other subjects in an interactive graph.

Use [Docker Compose](#run-locally) for the full application. The [Azure Kubernetes Service setup](#azure-kubernetes-service) covers the web app, Document Manager and parser.

<img src="assets/web_app.png" alt="Docspace document list and preview" width="950" />

## Run locally

You'll need Git, Docker with the Compose plugin and an OpenRouter API key.

```sh
git clone --branch dev https://github.com/Lahdhirim/RAG_GENAI-docspace-microservices.git docspace
cd docspace
```

Copy [`.env.example`](.env.example) to `.env` in the repository root. Replace the placeholders below. The example already includes the model IDs and the Docker network addresses.

| Variables | What to set |
| --- | --- |
| `MYSQL_DATABASE`, `MYSQL_ROOT_PASSWORD` | A database name and password for MySQL |
| `GRAPH_DATABASE_PASSWORD` | A password for the Neo4j user `neo4j` |
| `PARSING_MODEL_API_KEY` | OpenRouter key for PDF conversion |
| `LLM_API_KEY`, `EMBEDDING_API_KEY` | OpenRouter keys for Cognee's extraction and embedding models |
| `AGENT_MODEL_API_KEY` | OpenRouter key for chat |

You can use one OpenRouter key for all four model settings. Keep `.env` private.

> Running the containers locally still sends page images, document text and chat context to external models through OpenRouter. Start with a PDF you're comfortable sharing.

Create `data/bronze/` if needed and put a PDF there. Subfolders work too. Start the stack from the repository root.

```sh
docker compose up -d --build
docker compose ps
```

Open [Docspace](http://localhost:4200). In **Documents**, check that the file appears and open its Markdown preview once parsing finishes. A PDF at `data/bronze/reports/example.pdf` produces `data/silver/reports/example.md`.

Follow ingestion under **Graph jobs**. When the file is ingested, select **Refresh graph** on the **Graph** page or start a conversation in **AI agent**. Try asking “What are the main findings in this report? Cite the passages.”

## How it works

| Component | Role | Local access |
| --- | --- | --- |
| [Web app](src/app/README.md) | Angular interface for files, jobs, the graph and chat sessions | [Open app](http://localhost:4200) |
| [Document Manager](src/services/doc_manager_service/README.md) | Scans files every 20 seconds, submits jobs and stores their status in MySQL | [API docs](http://localhost:8000/docs) |
| [Parser](src/services/parser_service/README.md) | Three workers share one Redis queue. Each PDF goes to one Docling worker. | [API docs](http://localhost:8001/docs) |
| [Graph RAG](src/services/graph_rag_service/README.md) | Cognee ingests Markdown in batches of up to 25 files and writes the graph to Neo4j | [API docs](http://localhost:8002/docs) |
| [Agent](src/services/agent_service/README.md) | OpenCode runs chat sessions and starts a Python MCP server in the same container | [Chat](http://localhost:4200/agent) |

```mermaid
flowchart LR
    UI[Web app] --> Manager[Document Manager API]
    Manager --> DB[(MySQL)]
    Worker[Document Manager worker] --> DB
    Worker --> Parser[Parser API]
    Parser --> PQ["Redis · parsing_jobs"] --> Parse[3 Docling workers]
    Parse -->|Markdown| Files[(silver/)]
    Parse -->|Vision model| Router[OpenRouter]
    Worker -->|Batch of paths| Graph[Graph API]
    Graph --> GQ["Redis · graph_rag_jobs"] --> Cognee["Graph worker · Cognee"]
    Files --> Cognee
    Cognee --> Neo[(Neo4j)]
    Graph -->|Graph view| Neo
    Cognee -->|Extraction and embeddings| Router
    UI -->|Graph snapshot| Graph
    UI -->|Chat| Agent["OpenCode + MCP"]
    Agent -->|Chat model| Router
    Agent -->|GET /search| Graph
    Agent -->|10 pooled connections| DB
    Agent -->|Cypher| Neo
```

The agent can combine a Cypher query with passages from Cognee to check what a relationship means. For file dates and job status, it reads MySQL. See [config/local.yaml](config/local.yaml) for the service addresses, queues and connection pool size.

<details>
<summary>Screenshots and local tools</summary>

[phpMyAdmin](http://localhost:8080) connects to MySQL with server `db`. [Neo4j Browser](http://localhost:7474) connects to `bolt://localhost:7687`.

<img src="assets/phpAdmin.png" alt="Inspecting MySQL tables with phpMyAdmin" width="950" />

<img src="assets/parsing_jobs.png" alt="Parsing job history" width="950" />

<img src="assets/graph.png" alt="Example of a knowledge graph built from documents" width="950" />

[Explore a sample graph](https://lahdhirim.github.io/RAG_GENAI-docspace-microservices/graph.html)

</details>

## Stop and restart

```sh
docker compose down
docker compose up -d
```

PDFs and Markdown stay in `./data`. Named volumes keep MySQL, Redis, Neo4j, Cognee data and OpenCode sessions across restarts.

> `docker compose down -v` **deletes** the named volumes. The files in `./data` remain, but the next run may process them again.

## Azure Kubernetes Service

The [Kubernetes manifests](k8s/) deploy the web app, Document Manager and parser. MySQL, Redis and Azure Files run outside the cluster. GitHub Actions builds images, pushes them to Azure Container Registry and deploys them to AKS.

> **AKS limitation**
>
> The Graph API, graph worker, Neo4j and agent run in Compose only. The manager worker still calls the graph step after parsing. [config/azure.yaml](config/azure.yaml) has no graph URL or batch size, so that step can fail on AKS.

<img src="assets/aks_setup.png" alt="Docspace resources on Azure" width="950" />

### 1. Create Azure Resources

These are the names used in my setup. Replace them with your own when you configure the manifests and workflows.

| Azure Resource | Resource Name | Purpose |
|---|---|---|
| Resource Group | `rg-docspace-dev` | Groups the Azure infrastructure resources |
| Azure Container Registry | `acrdocspacedev01` | Stores application Docker images |
| Azure Kubernetes Service | `aks-docspace-dev01` | Hosts the application microservices |
| Azure Database for MySQL Flexible Server | `mysql-docspace-dev01` | Stores application metadata |
| Azure Managed Redis | `redis-docspace-dev01` | Manages parsing job queues |
| Azure Storage Account | `stdocspacedev01` | Provides persistent shared storage |
| Azure Key Vault | `kv-docspace-dev01` | Securely stores application secrets |

#### AKS Configuration

When creating the AKS cluster, enable these features.

- Microsoft Entra ID authentication.
- Azure RBAC for Kubernetes authorization.
- OIDC Issuer.
- Microsoft Entra Workload Identity.
- Azure Key Vault Secrets Provider add-on.
- Azure Files CSI driver.

I used a single `Standard_D4ds_v4` node for development. Size your node pool for the three parsing workers and the other pods.

#### MySQL Configuration

Use these values for the application database.

- Database name: `intelligent_sharepoint`
- Administrator username: `docspaceadmin`
- Administrator password: store securely in Azure Key Vault.

#### Redis Configuration

Enable Access Key authentication and use TLS for Redis connections.

#### Storage Configuration

Create an Azure File Share named `documents` inside the storage account.

Give the file share the same structure as the local data folder.

```text
documents/
├── bronze/
└── silver/
```

The File Share is mounted as shared persistent storage across the document management and parsing microservices using a Kubernetes PersistentVolume and PersistentVolumeClaim.

### 2. Create Managed Identities

Create three User-Assigned Managed Identities to allow application workloads to securely access Azure Key Vault without storing Azure credentials inside containers.

| Managed Identity | Kubernetes ServiceAccount | Namespace |
|---|---|---|
| `id-docspace-document-manager` | `doc-manager` | `docspace` |
| `id-docspace-parser-api` | `parsing-api` | `docspace` |
| `id-docspace-parser-worker` | `parser-worker` | `docspace` |

#### Configure federated identity credentials

For each Managed Identity, navigate to **Federated credentials → Add credential** and select **Kubernetes accessing Azure resources**.

Use the Azure CLI to get the issuer URL for your cluster.

```bash
az aks show \
  --resource-group rg-docspace-dev \
  --name aks-docspace-dev01 \
  --query oidcIssuerProfile.issuerUrl \
  --output tsv
```

Create one federated credential per service account.

| Managed Identity | Subject |
|---|---|
| `id-docspace-document-manager` | `system:serviceaccount:docspace:doc-manager` |
| `id-docspace-parser-api` | `system:serviceaccount:docspace:parsing-api` |
| `id-docspace-parser-worker` | `system:serviceaccount:docspace:parser-worker` |

Use the same issuer and audience for all three credentials.

- Set **Issuer** to the AKS OIDC issuer URL.
- Set **Audience** to `api://AzureADTokenExchange`.

Save the Client ID of each Managed Identity for the GitHub Actions configuration.

### 3. Create a Microsoft Entra Application for GitHub Actions

Create an application registration in Microsoft Entra ID named `github-actions-docspace`.

In the Azure portal, open **Microsoft Entra ID → App registrations → New registration**.

GitHub Actions uses this identity to push images to ACR and deploy to AKS.

#### Configure GitHub OIDC Federation

In the app registration, open **Certificates & secrets → Federated credentials → Add credential**.

Select **GitHub Actions deploying Azure resources** and enter the values below.

| Parameter | Value |
|---|---|
| Organization | GitHub repository owner |
| Organization ID | GitHub organization ID |
| Repository | Docspace repository name |
| Repository ID | GitHub repository ID |
| Entity type | Branch |
| Branch | `main` |
| Issuer | `https://token.actions.githubusercontent.com` |
| Audience | `api://AzureADTokenExchange` |

You can find `id` and `owner.id` in the [GitHub repository metadata](https://api.github.com/repos/Lahdhirim/RAG_GENAI-docspace-microservices).

Keep these IDs for the repository secrets in step 8.

- Application (Client) ID.
- Directory (Tenant) ID.
- Azure Subscription ID.

GitHub Actions uses OIDC authentication, so no Azure application client secret is required.

### 4. Configure Azure Key Vault Secrets

Configure Azure Key Vault to use the Azure RBAC permission model.

Add these secrets to the vault.

| Secret Name | Value |
|---|---|
| `mysql-admin-password` | MySQL administrator password |
| `redis-access-key` | Azure Redis Access Key (can be retrieved from the Azure portal) |
| `parsing-model-api-key` | API key of the parsing model provider |

These secrets are retrieved by application workloads through the Azure Key Vault Secrets Store CSI driver and exposed as Kubernetes Secrets.

### 5. Configure Azure Roles and Permissions

Configure the required role assignments through the **Access control (IAM)** section of each Azure resource.

#### Azure Container Registry

| Identity | Role | Purpose |
|---|---|---|
| `github-actions-docspace` | `AcrPush` | Allows GitHub Actions to push Docker images |
| AKS kubelet identity | `AcrPull` | Allows AKS nodes to pull Docker images |

These roles assume that the registry uses the standard RBAC registry permission mode.

#### Azure Kubernetes Service

Assign the following roles to the `github-actions-docspace` service principal at the AKS resource scope.

| Role | Purpose |
|---|---|
| Azure Kubernetes Service Cluster User Role | Allows GitHub Actions to retrieve cluster credentials |
| Azure Kubernetes Service RBAC Writer | Allows GitHub Actions to manage namespaced Kubernetes resources |
| `github-actions-docspace` (custom role) | Provides additional permissions required for cluster-scoped resources |

The custom role must include the permissions required to create and update PersistentVolumes, which are cluster-scoped resources.

Add the following permissions to the custom role.

```json
{
  "DataActions": [
    "Microsoft.ContainerService/managedClusters/customresources/read",
    "Microsoft.ContainerService/managedClusters/customresources/write",
    "Microsoft.ContainerService/managedClusters/persistentvolumes/read",
    "Microsoft.ContainerService/managedClusters/persistentvolumes/write"
  ]
}
```

#### Azure Key Vault

Assign the **Key Vault Secrets User** role to each Managed Identity at the corresponding secret scope.

| Managed Identity | Secret |
|---|---|
| `id-docspace-document-manager` | `mysql-admin-password` |
| `id-docspace-parser-api` | `redis-access-key` |
| `id-docspace-parser-worker` | `redis-access-key` |
| `id-docspace-parser-worker` | `parsing-model-api-key` |

This configuration follows the principle of least privilege by granting each workload access only to the secrets it requires.

#### Azure Storage Account

Assign the following roles to the AKS cluster managed identity at the storage account scope.

| Role | Purpose |
|---|---|
| Reader | Allows AKS to retrieve storage account information |
| Storage Account Key Operator Service Role | Allows AKS to retrieve storage account access keys for Azure Files mounting |

Ensure that the storage account supports the SMB authentication mechanism used by the Azure Files CSI driver.

### 6. Configure Network Access

#### Azure Database for MySQL

Retrieve the public outbound IP address or addresses used by the AKS cluster.

Open **Networking → Firewall rules** on the MySQL Flexible Server.

Add firewall rules allowing the AKS outbound public IP addresses to access the MySQL server.

| Parameter | Value |
|---|---|
| Rule name | `aks-outbound` |
| Start IP address | AKS outbound public IP |
| End IP address | AKS outbound public IP |

#### Web Application Access

The web application is exposed through a Kubernetes Service of type `LoadBalancer`.

Access is restricted to authorized public IP addresses using `loadBalancerSourceRanges`.

The authorized IP address is injected during deployment through a GitHub Actions secret instead of being stored in the repository.

### 7. Configure Application and Kubernetes Settings

Before deploying the application, ensure that the Azure resource names and endpoints match the values defined in the repository.

| Configuration File | Purpose |
|---|---|
| `config/azure.yaml` | Azure-specific application configuration |
| `k8s/configmap.yaml` | Application environment variables and Azure endpoints |
| `k8s/namespace.yaml` | Kubernetes namespace definition |
| `k8s/storage/` | Azure Files PersistentVolume and PersistentVolumeClaim |
| `k8s/serviceaccounts/` | Kubernetes ServiceAccounts and Workload Identity configuration |
| `k8s/secretproviderclasses/` | Azure Key Vault secret integration |
| `k8s/deployments/` | Application workload definitions |
| `k8s/services/` | Internal and external application networking |
| `.github/workflows/` | Automated CI/CD pipelines |

Update the resource names, endpoints, and storage configuration if different Azure resource names are used.

### 8. Configure GitHub Actions Secrets

In your repository, open **Settings → Secrets and variables → Actions → New repository secret**.

Add the following repository secrets.

| Secret Name | Description |
|---|---|
| `AZURE_CLIENT_ID` | Client ID of the GitHub Actions Entra application |
| `AZURE_TENANT_ID` | Microsoft Entra Tenant ID |
| `AZURE_SUBSCRIPTION_ID` | Azure Subscription ID |
| `DOC_MANAGER_CLIENT_ID` | Client ID of the Document Manager Managed Identity |
| `PARSING_API_CLIENT_ID` | Client ID of the Parsing API Managed Identity |
| `PARSING_WORKER_CLIENT_ID` | Client ID of the Parser Worker Managed Identity |
| `DOCKERHUB_USERNAME` | Docker Hub account username |
| `DOCKERHUB_TOKEN` | Docker Hub access token used to authenticate image pulls |
| `ALLOWED_IP` | Authorized public IP address in CIDR notation, such as `203.0.113.10/32` |

Docker Hub authentication is used during Docker image builds to reduce anonymous pull rate-limit issues.

The GitHub Actions workflows inject the required configuration values into Kubernetes manifests during deployment.

### 9. Deploy the Application

Navigate to the **Actions** tab of the GitHub repository.

Select the **Docspace CI/CD** workflow, click **Run workflow**, and select the `main` branch.

The workflow detects which files changed and deploys shared infrastructure first. The Document Manager, parsing API, parser worker and web app workflows then run in parallel.

The infrastructure workflow creates the Kubernetes namespace, ConfigMap, PersistentVolume, and PersistentVolumeClaim.

Each application workflow manages its own Docker image build, ServiceAccounts, SecretProviderClasses, Deployments, and Services where applicable.

Subsequent pushes to the `main` branch automatically trigger the relevant workflows based on the modified files.

### 10. Access the Application

Use the Azure CLI to connect to the cluster.

```bash
az login

az aks get-credentials \
  --resource-group rg-docspace-dev \
  --name aks-docspace-dev01 \
  --overwrite-existing

kubelogin convert-kubeconfig -l azurecli
```

Get the public IP of the web app.

```bash
kubectl get svc web-app -n docspace
```

Use the address in the `EXTERNAL-IP` column to open the app.

```text
http://<EXTERNAL-IP>
```

The LoadBalancer exposes port `80` and forwards traffic to the Angular application running on port `4200`.

Only clients matching the configured authorized IP range can access the application.

This deployment is intended for development purposes. Production deployments should additionally implement HTTPS, application authentication, monitoring, and appropriate network security controls.

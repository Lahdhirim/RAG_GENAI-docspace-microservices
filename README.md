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
    <img src="assets/phpAdmin.png" alt="phpMyAdmin" width="950", height="550"/>
</div>

## Parsing Service (Docling, OpenRouter and Redis Queue)

The Parsing Service handles the actual document processing.
It uses Docling to convert PDF documents into structured Markdown, with a vision-language model accessed through OpenRouter.
Parsing jobs are managed using Redis Queue (RQ), allowing the API to submit jobs without waiting for the parsing process to finish.

The service is split into two components:

- **Parsing API**: receives parsing requests, adds jobs to Redis, and exposes their status.
- **Parsing Workers**: consume jobs from the queue, process documents, and save the extracted Markdown content.

Docker Compose and AKS both run three workers on the `parsing_jobs` queue. Only the workers install Docling.

<div style="text-align: center;">
    <img src="assets/parsing_jobs.png" alt="Parsing Jobs" width="950", height="550"/>
</div>

## Graph-RAG Service (Cognee, OpenRouter, Neo4j)
Available soon. This service will leverage Cognee and OpenRouter for processing, and Neo4j for graph-based storage and retrieval of document relationships.

### Interactive Graph-RAG
<div style="text-align: center;">
    <img src="assets/graph.png" alt="Graph-RAG" width="950", height="550"/>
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
    <img src="assets/web_app.png" alt="Frontend Application" width="950", height="550"/>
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

<div style="text-align: center;">
    <img src="assets/local_setup.png" alt="Local Setup" width="950", height="550"/>
</div>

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

## Local Kubernetes Setup
Available soon. Instructions for deploying the project on Kubernetes clusters will be provided here. This will include setting up the necessary Kubernetes resources, configuring persistent storage, and managing the application lifecycle within a cluster environment.

## Azure AKS Setup (Only for Web Application, Document Manager and Parser Service)

This section describes how to deploy Docspace on Azure Kubernetes Service (AKS) using Azure-managed services, Workload Identity, Azure Key Vault, and GitHub Actions for automated CI/CD.

> **Deployment Scope:** The current Azure AKS setup covers only the Web Application, Document Manager, and Parser Service. The Graph and Agentic components are not included in this deployment due to their higher computational requirements and associated infrastructure costs. These components will initially be developed and tested locally, with future AKS integration requiring more powerful compute nodes and potentially GPU-enabled node pools.

<div style="text-align: center;">
    <img src="assets/aks_setup.png" alt="AKS Setup" width="950", height="550"/>
</div>

### 1. Create Azure Resources

Create a resource group and provision the following Azure resources:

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

Enable the following features when creating the AKS cluster:

- Microsoft Entra ID authentication.
- Azure RBAC for Kubernetes authorization.
- OIDC Issuer.
- Microsoft Entra Workload Identity.
- Azure Key Vault Secrets Provider add-on.
- Azure Files CSI driver.

Ensure that the node pool has sufficient CPU and memory resources to run all application workloads. In my setup, I selected one node with Standard_D4ds_v4 VM size (Free Tier).

#### MySQL Configuration

Create the application database:

- Database name: `intelligent_sharepoint`
- Administrator username: `docspaceadmin`
- Administrator password: store securely in Azure Key Vault.

#### Redis Configuration

Enable Access Key authentication and use TLS for Redis connections.

#### Storage Configuration

Create an Azure File Share named `documents` inside the storage account.

Create the following directories inside the File Share:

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

#### Configure Federated Identity Credentials

For each Managed Identity, navigate to **Federated credentials → Add credential** and select **Kubernetes accessing Azure resources**.

Retrieve the AKS OIDC Issuer URL:

```bash
az aks show \
  --resource-group rg-docspace-dev \
  --name aks-docspace-dev01 \
  --query oidcIssuerProfile.issuerUrl \
  --output tsv
```

Configure each Federated Identity Credential using the following parameters:

| Managed Identity | Subject |
|---|---|
| `id-docspace-document-manager` | `system:serviceaccount:docspace:doc-manager` |
| `id-docspace-parser-api` | `system:serviceaccount:docspace:parsing-api` |
| `id-docspace-parser-worker` | `system:serviceaccount:docspace:parser-worker` |

All three credentials must use:

- **Issuer:** AKS OIDC Issuer URL.
- **Audience:** `api://AzureADTokenExchange`.

Save the Client ID of each Managed Identity for the GitHub Actions configuration.

### 3. Create a Microsoft Entra Application for GitHub Actions

Create an application registration in Microsoft Entra ID named `github-actions-docspace`.

Navigate to:

**Microsoft Entra ID → App registrations → New registration**

The application is used by GitHub Actions to authenticate against Azure, push Docker images to ACR, and deploy Kubernetes resources to AKS.

#### Configure GitHub OIDC Federation

Navigate to the application registration:

**Certificates & secrets → Federated credentials → Add credential**

Select **GitHub Actions deploying Azure resources** and configure the following parameters:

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

> **Tip:** The repository ID and its owner's ID can be retrieved using the GitHub REST API. For a repository located at https://github.com/<owner>/<repository>, navigate to https://api.github.com/repos/<owner>/<repository>. The JSON response contains the repository ID (id) and the owner's ID (owner.id).

Save the following identifiers:

- Application (Client) ID.
- Directory (Tenant) ID.
- Azure Subscription ID.

GitHub Actions uses OIDC authentication, so no Azure application client secret is required.

### 4. Configure Azure Key Vault Secrets

Configure Azure Key Vault to use the Azure RBAC permission model.

Create the following secrets:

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

Include the following data actions in the custom role definition:

```json
"DataActions": [
    "Microsoft.ContainerService/managedClusters/customresources/read",
    "Microsoft.ContainerService/managedClusters/customresources/write",
    "Microsoft.ContainerService/managedClusters/persistentvolumes/read",
    "Microsoft.ContainerService/managedClusters/persistentvolumes/write"
]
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

Navigate to the MySQL Flexible Server:

**Networking → Firewall rules**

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

Navigate to the GitHub repository:

**Settings → Secrets and variables → Actions → New repository secret**

Create the following repository secrets:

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

The main workflow orchestrates the deployment in the following order:

1. Detect repository changes.
2. Deploy shared Kubernetes infrastructure.
3. Build and deploy the Document Manager.
4. Build and deploy the Parsing API.
5. Build and deploy the Parser Workers.
6. Build and deploy the Web Application.

The application workflows run in parallel after the infrastructure deployment completes successfully.

The infrastructure workflow creates the Kubernetes namespace, ConfigMap, PersistentVolume, and PersistentVolumeClaim.

Each application workflow manages its own Docker image build, ServiceAccounts, SecretProviderClasses, Deployments, and Services where applicable.

Subsequent pushes to the `main` branch automatically trigger the relevant workflows based on the modified files.

### 10. Access the Application

Connect to the AKS cluster:

```bash
az login

az aks get-credentials \
  --resource-group rg-docspace-dev \
  --name aks-docspace-dev01 \
  --overwrite-existing

kubelogin convert-kubeconfig -l azurecli
```

Retrieve the public IP address of the Web Application LoadBalancer:

```bash
kubectl get svc web-app -n docspace
```

Open the application in a web browser:

```text
http://<EXTERNAL-IP>
```

The LoadBalancer exposes port `80` and forwards traffic to the Angular application running on port `4200`.

Only clients matching the configured authorized IP range can access the application.

This deployment is intended for development purposes. Production deployments should additionally implement HTTPS, application authentication, monitoring, and appropriate network security controls.


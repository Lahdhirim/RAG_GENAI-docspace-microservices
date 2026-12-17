# Docspace web app

Open [Documents](http://localhost:4200/documents) to preview a PDF or its Markdown. Select **View parsing status** to see that document's jobs. [Parsing](http://localhost:4200/parsing) lists all jobs.

The UI is read-only. Add PDFs to the [shared folder](../../README.md#run-locally-with-docker-compose).

## Run Angular outside Docker

Use Node.js 22.12+ on the 22.x line. Start at the repository root with `.env` configured and port 4200 free.

```sh
docker compose up -d --build doc-manager-api
cd src/app
npm ci
mkdir -p .angular
sed 's/doc-manager-api/127.0.0.1/' proxy.conf.cjs > .angular/proxy.local.cjs
npm start -- --proxy-config .angular/proxy.local.cjs
```

This starts MySQL and the API. A fresh database stays empty until you start the workers. To enable parsing, run `docker compose up -d --build doc_manager_worker parsing_worker` from the repository root.

## Checks

From `src/app`, run `npm test` and `npm run build`. For browser tests, run `npx playwright install chromium` once, then `npm run test:e2e`.

## How requests reach the API

In Compose and AKS, the [Angular proxy](proxy.conf.cjs) targets `http://doc-manager-api:8000`. The local copy above uses `127.0.0.1` instead. Browser navigation to `/documents` loads Angular. JSON requests go to FastAPI.

On AKS, the [load balancer](../../k8s/services/web-app.yaml) accepts HTTP from `ALLOWED_IP` on port 80 and forwards it to the web pod on port 4200.

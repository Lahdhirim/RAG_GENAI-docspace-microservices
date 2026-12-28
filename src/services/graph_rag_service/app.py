import os
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import cognee
import redis
from cognee.infrastructure.databases.graph import get_graph_engine
from cognee.modules.engine.operations.setup import setup
from fastapi import FastAPI, Response
from fastapi.responses import HTMLResponse
from models.document_status import DocumentStatus
from pydantic import BaseModel
from rq import Queue
from utils.job_status import JobStatus, status_mapping
from utils.logger import create_logger

from config import REDIS_URL

logger = create_logger("graph_service", "logs/graph_rag_service.log")


# Initialize FastAPI app
async def get_dataset_id():
    """Get the ID of the docspace dataset."""
    datasets = await cognee.datasets.list_datasets()

    for dataset in datasets:
        if dataset.name == "docspace":
            return dataset.id

    return None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize Cognee resources at startup."""

    await setup()
    app.state.graph = await get_graph_engine()
    app.state.dataset_id = await get_dataset_id()

    logger.info("[GRAPH SERVICE] Cognee initialized.")

    yield


app = FastAPI(lifespan=lifespan)
logger.info("[GRAPH SERVICE] FastAPI app initialized.")

# Redis service
redis_conn = redis.Redis.from_url(REDIS_URL)
jobs_queue = Queue("graph_rag_jobs", connection=redis_conn)
logger.info("[GRAPH SERVICE] Connected to Redis and initialized jobs queue.")


@app.get("/")
def read_root():
    """Return a welcome message."""
    return {"message": "Hello from graph-service!"}


@app.get("/health")
async def health_check():
    return {"status": "OK"}


@app.post("/visualize_graph", response_class=HTMLResponse)
async def visualize_graph():
    """Render the current Docspace graph on demand."""
    if await get_dataset_id() is None:
        return Response(status_code=204)

    with TemporaryDirectory() as directory:
        html = await cognee.visualize_graph(
            str(Path(directory) / "graph.html"),
            dataset="docspace",
            full=True,
            include_session_events=False,
        )

    return HTMLResponse(
        html,
        headers={
            "Cache-Control": "no-store",
            "Content-Security-Policy": "sandbox allow-scripts",
        },
    )


class JobResponse(BaseModel):
    """Status and result of a graph job."""

    job_id: str | None = None
    documents: dict
    submitted_at: datetime | None = None
    status: JobStatus
    started_at: datetime | None = None
    finished_at: datetime | None = None
    waiting_duration: float | None = None
    execution_duration: float | None = None
    error: str | None = None


class DocumentInput(BaseModel):
    document_id: str
    silver_relative_path: str
    filename: str


@app.post("/submit")
def submit_ingestion_job(job_data: list[DocumentInput]) -> JobResponse:
    """Enqueue a new ingestion job for the provided documents."""
    logger.info(
        f"[GRAPH SERVICE SUBMIT INGESTION JOB] Submitting ingestion job for {len(job_data)} documents"
    )

    # Filter out documents that do not exist
    documents = {}
    for document in job_data:
        # Check if the document exists
        if os.path.exists(document.silver_relative_path):
            documents[document.document_id] = {
                "status": DocumentStatus.PENDING,
                "silver_relative_path": document.silver_relative_path,
            }
        else:
            documents[document.document_id] = {
                "status": DocumentStatus.NOT_FOUND,
                "silver_relative_path": document.silver_relative_path,
            }
            logger.warning(
                f"[GRAPH SERVICE SUBMIT INGESTION JOB] Document {document.filename} not found: {document.silver_relative_path}"
            )

    # Enqueue only if there are valid documents
    if not any(doc["status"] == DocumentStatus.PENDING for doc in documents.values()):
        logger.warning("[GRAPH SERVICE SUBMIT INGESTION JOB] No valid documents found.")
        return JobResponse(
            documents=documents,
            status=JobStatus.FAILED,
            error="No valid documents found.",
        )

    try:
        job = jobs_queue.enqueue(
            "components.cognee_methods.ingest_documents",
            documents,
            meta={"documents": documents},
            job_timeout=600,
        )
        logger.info(
            f"[GRAPH SERVICE SUBMIT INGESTION JOB] Job enqueued with ID: {job.id} for {len(documents)} documents"
        )
        return JobResponse(
            job_id=job.id,
            documents=documents,
            submitted_at=datetime.now(),
            status=JobStatus.QUEUED,
        )

    except Exception as e:
        logger.error(
            f"[GRAPH SERVICE SUBMIT INGESTION JOB] Failed to enqueue job: {str(e)}"
        )
        return JobResponse(
            job_id=None,
            documents=documents,
            status=JobStatus.FAILED,
            error=f"Failed to enqueue ingestion job: {e}",
        )


@app.get("/job_status/{job_id}")
def get_job_status(job_id: str) -> JobResponse:
    """Return the status, timings and result of a graph job from the queue."""

    # Fetch the job from the queue
    job = jobs_queue.fetch_job(job_id)

    # Job not found in the queue
    if job is None:
        logger.warning(f"[GRAPH SERVICE GET JOB STATUS] Job not found: {job_id}")
        return JobResponse(
            job_id=job_id,
            documents={},
            status=JobStatus.NOT_FOUND,
            error=f"Job with ID {job_id} not found in the queue.",
        )

    # Get job and document statuses
    rq_status = job.get_status(refresh=True)
    job_status = status_mapping.get(rq_status, JobStatus.NOT_STARTED)
    documents = job.get_meta(refresh=True).get("documents", {})
    logger.info(
        f"[GRAPH SERVICE GET JOB STATUS] Job {job_id} has status: {job_status} with {len(documents)} documents"
    )

    # Compute job duration
    submitted_at = job.enqueued_at
    started_at = job.started_at
    finished_at = job.ended_at
    waiting_duration = None
    execution_duration = None
    if submitted_at and started_at:
        waiting_duration = (started_at - submitted_at).total_seconds()
    if started_at and finished_at:
        execution_duration = (finished_at - started_at).total_seconds()

    # Get error if the job failed
    error = None
    if job_status == JobStatus.FAILED:
        error = job.exc_info

    return JobResponse(
        job_id=job_id,
        documents=documents,
        submitted_at=submitted_at,
        started_at=started_at,
        finished_at=finished_at,
        waiting_duration=waiting_duration,
        execution_duration=execution_duration,
        status=job_status,
        error=error,
    )


@app.get("/check_document/{document_path:path}")
async def check_document(document_path: str) -> dict:
    """Check if a document exists in the Cognee dataset."""

    if app.state.dataset_id is None:
        logger.warning("[CHECK DOCUMENT] Dataset ID not set, fetching...")
        app.state.dataset_id = await get_dataset_id()

    if app.state.dataset_id is None:
        logger.error("[CHECK DOCUMENT] Failed to fetch dataset ID.")
        return {"exists": False}

    # Fetch current documents from the database
    documents = await cognee.datasets.list_data(app.state.dataset_id)

    # Check if the document exists in the current dataset
    document_uri = Path(document_path).resolve().as_uri()
    return {
        "exists": any(doc.original_data_location == document_uri for doc in documents)
    }


CYPHER_RULES = (
    "Cypher rules: never use query parameters ($name, $substring, ...). "
    "Inline every literal value directly in the query."
)


@app.get("/query")
async def query_cognee(query: str) -> dict:
    """Query the Cognee dataset."""

    results = await cognee.recall(
        query_text=(f"{query}\n{CYPHER_RULES}"),
        query_type=cognee.SearchType.NATURAL_LANGUAGE,
        datasets=["docspace"],
    )

    if not results:
        logger.warning("[QUERY COGNEE] No results found for query: %s", query)
        return {"results": [], "error": "No results found for query."}

    logger.info("[QUERY COGNEE] Found %d results for query: %s", len(results), query)
    return {"results": results, "error": "No error."}


@app.get("/search")
async def search_documents(text: str, top_k: int = 10) -> dict:
    """Search documents in the Cognee dataset based on text similarity."""

    results = await cognee.search(
        query_text=text,
        top_k=top_k,
        query_type=cognee.SearchType.CHUNKS,
        datasets=["docspace"],
    )

    if not results:
        logger.warning(
            "[SEARCH DOCUMENTS] No results found for query: %s with top_k: %d",
            text,
            top_k,
        )
        return {"results": [], "error": "No results found for query."}

    logger.info(
        "[SEARCH DOCUMENTS] Found %d results for query: %s with top_k: %d",
        len(results),
        text,
        top_k,
    )
    return {"results": results, "error": "No error."}

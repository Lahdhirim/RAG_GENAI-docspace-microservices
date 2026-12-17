import os
from contextlib import asynccontextmanager
from datetime import datetime

import redis
from cognee.infrastructure.databases.graph import get_graph_engine
from fastapi import FastAPI
from models.document_status import DocumentStatus
from pydantic import BaseModel
from rq import Queue
from utils.job_status import JobStatus, status_mapping
from utils.logger import create_logger

from config import REDIS_URL

logger = create_logger("graph_service", "logs/graph_rag_service.log")


# Initialize graph engine
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("[GRAPH SERVICE] Starting Graph Service.")
    app.state.graph = await get_graph_engine()
    yield


# Initialize FastAPI app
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
    """Check graph connectivity."""
    await app.state.graph.get_graph_data()
    return {"status": "OK"}


class JobResponse(BaseModel):
    """Status and result of a graph job."""

    job_id: str | None = None
    documents: dict[str, DocumentStatus]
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
    found_documents = []
    documents = {}
    for document in job_data:
        # Check if the document exists
        if os.path.exists(document.silver_relative_path):
            found_documents.append(document.model_dump())
            documents[document.document_id] = DocumentStatus.PENDING.value
        else:
            documents[document.document_id] = DocumentStatus.NOT_FOUND.value
            logger.warning(
                f"[GRAPH SERVICE SUBMIT INGESTION JOB] Document not found: {document.silver_relative_path}"
            )

    # Enqueue only if there are valid documents
    if not found_documents:
        return JobResponse(
            documents=documents,
            status=JobStatus.FAILED,
            error="No valid documents found.",
        )

    try:
        job = jobs_queue.enqueue(
            "components.ingest.ingest_documents",
            found_documents,
            meta={"documents": documents},
            job_timeout=600,
        )
        logger.info(
            f"[GRAPH SERVICE SUBMIT INGESTION JOB] Job enqueued with ID: {job.id} for {len(found_documents)} documents"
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
        for doc in found_documents:
            documents[doc["document_id"]] = DocumentStatus.FAILED.value
        return JobResponse(
            job_id=None,
            documents=documents,
            status=JobStatus.FAILED,
            error=f"Failed to enqueue ingestion job: {e}",
        )


@app.delete("/delete")
def submit_deletion_job(job_data: list[DocumentInput]) -> JobResponse:
    """Enqueue a batch of documents for deletion from Cognee."""
    logger.info(
        f"[GRAPH SERVICE SUBMIT DELETION JOB] Submitting deletion job for {len(job_data)} documents"
    )

    documents = {doc.document_id: DocumentStatus.PENDING.value for doc in job_data}
    if not documents:
        return JobResponse(
            documents=documents,
            status=JobStatus.FAILED,
            error="No documents provided.",
        )

    try:
        job = jobs_queue.enqueue(
            "components.delete.delete_documents",
            [doc.model_dump() for doc in job_data],
            meta={"documents": documents},
            job_timeout=600,
        )
        logger.info(
            f"[GRAPH SERVICE SUBMIT DELETION JOB] Job enqueued with ID: {job.id} for {len(documents)} documents"
        )
        return JobResponse(
            job_id=job.id,
            documents=documents,
            submitted_at=datetime.now(),
            status=JobStatus.QUEUED,
        )

    except Exception as e:
        logger.error(
            f"[GRAPH SERVICE SUBMIT DELETION JOB] Failed to enqueue job: {str(e)}"
        )
        for doc in job_data:
            documents[doc.document_id] = DocumentStatus.FAILED.value
        return JobResponse(
            job_id=None,
            documents=documents,
            status=JobStatus.FAILED,
            error=f"Failed to enqueue deletion job: {e}",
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

from datetime import datetime
from urllib.parse import quote

import requests
from database.queries import (
    get_active_graph_jobs,
    get_documents_to_ingest,
    insert_graph_job,
    update_document_graph_submission_status,
    update_graph_job_status,
    update_ingestion_status,
)
from models.document import Document
from utils.job_status import JobStatus
from utils.logger import create_logger

from config import GRAPH_SERVICE_URL

logger = create_logger("graph_jobs", "logs/graph_jobs.log")


def get_redis_jobs_status(db_jobs: list[dict]) -> dict[str, dict]:
    """Fetch the current status of each job from the graph API."""
    job_updates = {}
    for db_job in db_jobs:
        db_job_id = db_job.get("job_id")

        try:
            response = requests.get(
                f"{GRAPH_SERVICE_URL}/job_status/{db_job_id}",
                timeout=10,
            )
            response.raise_for_status()
            job_updates[db_job_id] = response.json()

        except requests.RequestException as e:
            logger.error(
                "[GET REDIS JOBS STATUS] Failed to get status for job with ID %s, error: %s",
                db_job_id,
                e,
            )
            job_updates[db_job_id] = {"status": JobStatus.UNKNOWN, "error": str(e)}

    return job_updates


def update_jobs_status(job_updates: dict[str, dict]) -> None:
    """Update the status of graph jobs in the database."""
    updated_count = 0

    valid_statuses = {
        JobStatus.QUEUED,
        JobStatus.RUNNING,
        JobStatus.COMPLETED,
        JobStatus.FAILED,
        JobStatus.UNKNOWN,
        JobStatus.NOT_FOUND,
    }

    for job_id, job_data in job_updates.items():
        status = job_data.get("status")
        logger.info(
            "[UPDATE JOBS STATUS] Processing job %s with status %s",
            job_id,
            status,
        )

        if status not in valid_statuses:
            logger.warning(
                "[UPDATE JOBS STATUS] Skipping job %s with status %s",
                job_id,
                status,
            )
            continue

        for field in ("started_at", "finished_at"):
            if job_data.get(field):

                job_data[field] = datetime.fromisoformat(
                    job_data[field].replace("Z", "+00:00")
                ).replace(tzinfo=None)
        updated = update_graph_job_status(job_id, job_data)
        if updated:
            updated_count += 1

    logger.info(
        "[UPDATE JOBS STATUS] Successfully updated %d jobs.",
        updated_count,
    )


def update_is_ingested_status(job_updates: dict[str, dict]) -> None:
    """Update the ingestion status of documents for COMPLETED jobs."""
    updated_counts = 0

    for _, job_data in job_updates.items():
        status = job_data.get("status")
        if status == JobStatus.COMPLETED:
            documents = job_data.get("documents", {})
            for document_id, document_data in documents.items():
                if document_data.get("status") != "PROCESSED":
                    continue
                document_path = document_data.get("silver_relative_path")
                if not document_path:
                    continue
                try:
                    response = requests.get(
                        f"{GRAPH_SERVICE_URL}/check_document/{quote(document_path)}",
                        timeout=10,
                    )
                    response.raise_for_status()
                    exists = response.json().get("exists", False)
                    if exists:
                        logger.info(
                            "[UPDATE IS INGESTED STATUS] Document %s exists, updating ingestion status.",
                            document_id,
                        )
                        update_ingestion_status(document_id)
                        updated_counts += 1

                    else:
                        logger.warning(
                            "[UPDATE IS INGESTED STATUS] Document %s does not exist in the Cognee dataset.",
                            document_id,
                        )

                except requests.RequestException as e:
                    logger.error(
                        "[UPDATE IS INGESTED STATUS] Failed to check document %s: %s",
                        document_id,
                        str(e),
                    )

    logger.info(
        "[UPDATE IS INGESTED STATUS] Successfully updated ingestion status for %d documents.",
        updated_counts,
    )


def submit_ingestion_jobs(documents: list[Document]):
    """Send documents to the graph API and split them into submitted and failed jobs."""
    submitted_documents = {}
    failed_documents = {}
    inputs_documents = []

    for document in documents:
        inputs_documents.append(
            {
                "document_id": document.id,
                "silver_relative_path": document.silver_relative_path,
                "filename": document.filename,
            }
        )

    if not inputs_documents:
        logger.warning("[SUBMIT GRAPH JOBS] No documents to submit.")
        return submitted_documents, failed_documents

    logger.info(
        f"[SUBMIT GRAPH JOBS] Submitting graph jobs for {len(inputs_documents)} documents."
    )
    try:
        response = requests.post(
            f"{GRAPH_SERVICE_URL}/submit",
            json=inputs_documents,
            timeout=10,
        )
        response.raise_for_status()
        response_data = response.json()
        job_status = response_data.get("status")

        if job_status == JobStatus.QUEUED:
            logger.info(
                "[SUBMIT GRAPH JOBS] Successfully submitted graph jobs for %d documents.",
                len(inputs_documents),
            )
            documents_props = response_data.get("documents", {})
            for document in documents:
                submitted_documents[document.id] = {
                    "job_id": response_data.get("job_id"),
                    "document_id": document.id,
                    "document_status": documents_props.get(document.id, {}).get(
                        "status", "NOT_STARTED"
                    ),
                    "submitted_at": datetime.fromisoformat(
                        response_data.get("submitted_at")
                    ),
                    "status": job_status,
                    "error": None,
                }

        else:
            logger.error(
                "[SUBMIT GRAPH JOBS] Failed to submit graph jobs, status: %s",
                job_status,
            )
            for document in documents:
                failed_documents[document.id] = {
                    "job_id": None,
                    "document_props": None,
                    "submitted_at": None,
                    "status": JobStatus.FAILED,
                    "error": response_data.get("error"),
                }

    except requests.RequestException as e:
        logger.error(
            "[SUBMIT GRAPH JOBS] Failed to submit graph jobs due to request exception: %s",
            e,
        )
        for document in documents:
            failed_documents[document.id] = {
                "job_id": None,
                "document_props": None,
                "submitted_at": None,
                "status": JobStatus.FAILED,
                "error": str(e),
            }

    return submitted_documents, failed_documents


def update_documents_status(
    submitted_documents: dict[str, dict], failed_documents: dict[str, dict]
) -> None:
    """Record submitted jobs and update the submission status of each document."""

    for document_id, job_data in submitted_documents.items():
        insert_graph_job(job_data)
        update_document_graph_submission_status(document_id, "SUBMITTED", None)

    for document_id in failed_documents:
        update_document_graph_submission_status(
            document_id, "FAILED", failed_documents[document_id].get("error")
        )


def manage_graph_jobs():
    """Run one graph management cycle: ingest and delete documents from the graph."""
    logger.info("=" * 80)
    logger.info("[GRAPH JOBS] Submitting graph jobs.")

    # 1. Get active jobs from the database
    active_jobs = get_active_graph_jobs()
    logger.info("[GRAPH JOBS] Retrieved %d active graph jobs.", len(active_jobs))

    # 2. Get jobs status from the graph service (Redis Queue)
    redis_jobs_status = get_redis_jobs_status(db_jobs=active_jobs)

    # 3. Update jobs tables
    update_jobs_status(job_updates=redis_jobs_status)

    # 4. Update the ingestion status of documents in the database
    update_is_ingested_status(job_updates=redis_jobs_status)

    # 5. Retrieve the list of documnets that need ingestion
    documents_to_ingest = get_documents_to_ingest()
    logger.info(
        "[GRAPH JOBS] Retrieved %d documents to ingest.", len(documents_to_ingest)
    )

    # 6. Submit ingestion jobs to the graph service
    submitted_documents, failed_documents = submit_ingestion_jobs(documents_to_ingest)

    # 7. Update SQL documents tables
    update_documents_status(submitted_documents, failed_documents)

    logger.info("[GRAPH JOBS] Submitted documents: %s", submitted_documents)
    logger.info("[GRAPH JOBS] Failed documents: %s", failed_documents)
    logger.info("[GRAPH JOBS] Finished submitting ingestion jobs.")
    logger.info("=" * 80)
    return None

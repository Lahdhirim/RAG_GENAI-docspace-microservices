from datetime import datetime

import requests
from database.queries import (
    get_active_graph_jobs,
    update_graph_job_status,
    update_ingestion_status,
)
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
                document_path = document_data.get("silver_relative_path")
                try:
                    response = requests.get(
                        f"{GRAPH_SERVICE_URL}/check_document/{document_path}",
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

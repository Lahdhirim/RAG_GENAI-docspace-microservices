from datetime import datetime
from pathlib import Path
from uuid import uuid4

import requests
from database.queries import (
    get_active_parsing_jobs,
    get_documents_to_parse,
    get_parsed_content_query,
    insert_parsing_job,
    insert_reused_job_query,
    update_document_submission_status,
    update_is_parsed_status,
    update_job_status,
)
from models.document import Document
from utils.job_status import JobStatus
from utils.logger import create_logger

from config import DATA_DIR, PARSER_SERVICE_URL

logger = create_logger("parsing_jobs", "logs/parsing_jobs.log")


def submit_parsing_jobs(documents: list[Document]) -> tuple[dict, dict]:
    """Send documents to the parser API and split them into submitted and failed jobs."""
    submitted_documents = {}
    failed_documents = {}
    logger.info("[SUBMIT PARSING JOBS] Submitting parsing jobs")
    for document in documents:

        logger.info(
            "[SUBMIT PARSING JOBS] Submitting parsing job for document %s with ID %s and relative_path %s",
            document.filename,
            document.id,
            document.relative_path,
        )
        try:
            response = requests.post(
                f"{PARSER_SERVICE_URL}/submit",
                json={
                    "document_id": document.id,
                    "relative_path": document.relative_path,
                    "filename": document.filename,
                },
                timeout=10,
            )
            response.raise_for_status()
            reponse_data = response.json()
            job_status = reponse_data.get("status")

            if job_status == JobStatus.QUEUED:
                logger.info(
                    "[SUBMIT PARSING JOBS] Successfully submitted parsing job for document %s with ID %s and relative_path %s",
                    document.filename,
                    document.id,
                    document.relative_path,
                )
                submitted_documents[document.id] = {
                    "job_id": reponse_data.get("job_id"),
                    "document_id": reponse_data.get("document_id"),
                    "relative_path": reponse_data.get("document_path"),
                    "submitted_at": datetime.fromisoformat(
                        reponse_data.get("submitted_at")
                    ),
                    "status": job_status,
                    "error": None,
                }

            else:
                logger.error(
                    "[SUBMIT PARSING JOBS] Failed to submit parsing job for document %s with ID %s and relative_path %s, status: %s",
                    document.filename,
                    document.id,
                    document.relative_path,
                    job_status,
                )
                failed_documents[document.id] = {
                    "job_id": None,
                    "document_id": reponse_data.get("document_id"),
                    "relative_path": reponse_data.get("document_path"),
                    "status": JobStatus.FAILED,
                    "error": reponse_data.get("error"),
                }

        except requests.RequestException as e:
            logger.error(
                "[SUBMIT PARSING JOBS] Failed to submit parsing job for document %s with ID %s and relative_path %s, error: %s",
                document.filename,
                document.id,
                document.relative_path,
                e,
            )
            failed_documents[document.id] = {
                "job_id": None,
                "document_id": document.id,
                "relative_path": document.relative_path,
                "status": JobStatus.FAILED,
                "error": str(e),
            }

    return submitted_documents, failed_documents


def get_redis_jobs_status(db_jobs: list[dict]) -> dict[str, dict]:
    """Fetch the current status of each job from the parser API."""
    job_updates = {}
    for db_job in db_jobs:
        db_job_id = db_job.get("job_id")

        try:
            response = requests.get(
                f"{PARSER_SERVICE_URL}/job_status/{db_job_id}",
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
    """Update the status of parsing jobs in the database."""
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
                # MySQL DATETIME columns are timezone-naive.
                job_data[field] = datetime.fromisoformat(
                    job_data[field].replace("Z", "+00:00")
                ).replace(tzinfo=None)
        updated = update_job_status(job_id, job_data)
        if updated:
            updated_count += 1

    logger.info(
        "[UPDATE JOBS STATUS] Successfully updated %d jobs.",
        updated_count,
    )


def update_documents_status(
    submitted_documents: dict[str, dict], failed_documents: dict[str, dict]
) -> None:
    """Record submitted jobs and update the submission status of each document."""

    for document_id, job_data in submitted_documents.items():
        insert_parsing_job(job_data)
        update_document_submission_status(document_id, "SUBMITTED", None)

    for document_id in failed_documents:
        update_document_submission_status(
            document_id, "FAILED", failed_documents[document_id].get("error")
        )


def _reuse_result(document: Document, content: str) -> None:
    """Give the copy its own job and file, even if the original has moved."""
    relative = Path(document.relative_path)
    silver = DATA_DIR / "silver"
    output = silver / relative.with_suffix(".md")
    if (
        relative.is_absolute()
        or ".." in relative.parts
        or not output.resolve().is_relative_to(DATA_DIR.resolve() / "silver")
    ):
        raise ValueError("Invalid Markdown destination")

    output.parent.mkdir(parents=True, exist_ok=True)
    job_id = f"reuse-{uuid4()}"
    temporary = output.with_name(f".{job_id}.tmp")
    document_path = DATA_DIR / "bronze" / relative
    with insert_reused_job_query(
        document, job_id, str(document_path), content, str(output)
    ) as inserted:
        if not inserted:
            return
        try:
            temporary.write_text(content, encoding="utf-8")
            temporary.replace(output)
        except Exception:
            temporary.unlink(missing_ok=True)
            raise


def documents_to_submit(documents: list[Document]) -> list[Document]:
    """Submit documents that have no matching successful parse."""
    submissions = []
    for document in documents:
        content = get_parsed_content_query(document.content_hash, document.id)
        if content is None:
            submissions.append(document)
            continue

        try:
            _reuse_result(document, content)
        except (OSError, ValueError):
            logger.exception(
                "Could not save Markdown for %s. Will retry next scan.", document.id
            )
    return submissions


def manage_parsing_jobs():
    """Run one parsing cycle: refresh active jobs, then submit new documents."""
    logger.info("=" * 80)
    logger.info("[PARSING JOBS] Submitting parsing jobs.")

    # 1. Get active jobs from the database
    active_jobs = get_active_parsing_jobs()
    logger.info("[PARSING JOBS] Retrieved %d active parsing jobs.", len(active_jobs))

    # 2. Get jobs status from the parser service (Redis Queue)
    redis_jobs_status = get_redis_jobs_status(db_jobs=active_jobs)

    # 3. Update SQL documents and jobs tables
    update_jobs_status(redis_jobs_status)
    update_is_parsed_status()

    # 4. Reuse matching completed jobs before submitting any new ones
    documents_to_parse = documents_to_submit(get_documents_to_parse())
    logger.info(
        "[PARSING JOBS] Retrieved %d documents to parse.", len(documents_to_parse)
    )

    # 5. Submit parsing jobs to the parser service
    submitted_documents, failed_documents = submit_parsing_jobs(documents_to_parse)

    # 6. Update SQL documents tables
    update_documents_status(submitted_documents, failed_documents)

    logger.info("[PARSING JOBS] Submitted documents: %s", submitted_documents)
    logger.info("[PARSING JOBS] Failed documents: %s", failed_documents)
    logger.info("[PARSING JOBS] Finished submitting parsing jobs.")
    logger.info("=" * 80)
    return None

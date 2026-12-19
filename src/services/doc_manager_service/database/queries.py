import logging

from database.connection import connection
from models.document import Document

logger = logging.getLogger("database")
cursor = connection.cursor(dictionary=True)


##################################################### Document Queries ###############################################
def add_document_query(document: Document) -> None:
    """Insert a new document into the documents table."""
    try:
        cursor.execute(
            "INSERT INTO documents (id, relative_path, file_name, extension, content_hash, size_bytes, file_created_at, file_modified_at, file_accessed_at) VALUES (%s, %s, %s,%s, %s, %s, %s, %s, %s)",
            (
                document.id,
                document.relative_path,
                document.filename,
                document.extension,
                document.content_hash,
                document.size_bytes,
                document.file_created_at,
                document.file_modified_at,
                document.file_accessed_at,
            ),
        )
        connection.commit()
        logger.info("[ADD DOCUMENT] Document added successfully.")

    except Exception as e:
        logger.error(f"[ADD DOCUMENT] Error adding document: {e}")
        connection.rollback()
        raise


def mark_document_as_present_query(document_id: str) -> None:
    """Set is_present to TRUE for a restored document."""
    try:
        cursor.execute(
            "UPDATE documents SET is_present = TRUE WHERE id = %s AND is_present = FALSE",
            (document_id,),
        )

        if cursor.rowcount == 0:
            error = ValueError(f"No document updated for ID: {document_id}")
            logger.warning(f"[MARK DOCUMENT AS PRESENT] {error}")
            raise error

        connection.commit()
        logger.info(
            f"[MARK DOCUMENT AS PRESENT] Document marked as present: {document_id}"
        )

    except Exception as e:
        logger.error(
            f"[MARK DOCUMENT AS PRESENT] Error: {e}, Document ID: {document_id}"
        )
        connection.rollback()
        raise


def mark_document_as_deleted_query(document_id: str) -> None:
    """Set is_present to FALSE for an absent document."""
    try:
        cursor.execute(
            "UPDATE documents SET is_present = FALSE WHERE id = %s AND is_present = TRUE",
            (document_id,),
        )

        if cursor.rowcount == 0:
            error = ValueError(f"No document updated for ID: {document_id}")
            logger.warning(f"[MARK DOCUMENT AS DELETED] {error}")
            raise error

        connection.commit()
        logger.info(
            f"[MARK DOCUMENT AS DELETED] Document marked as absent: {document_id}"
        )

    except Exception as e:
        logger.error(
            f"[MARK DOCUMENT AS DELETED] Error: {e}, Document ID: {document_id}"
        )
        connection.rollback()
        raise


def get_documents_query() -> list[Document]:
    """Return all documents from the database."""
    try:
        cursor.execute("SELECT * FROM documents")
        rows = cursor.fetchall()
        documents = []
        for row in rows:
            documents.append(
                Document(
                    id=row["id"],
                    relative_path=row["relative_path"],
                    filename=row["file_name"],
                    extension=row["extension"],
                    content_hash=row["content_hash"],
                    size_bytes=row["size_bytes"],
                    file_created_at=row["file_created_at"],
                    file_modified_at=row["file_modified_at"],
                    file_accessed_at=row["file_accessed_at"],
                    is_present=row["is_present"],
                    parsing_submission_status=row["parsing_submission_status"],
                    parsing_submission_error=row["parsing_submission_error"],
                    is_parsed=row["is_parsed"],
                    graph_submission_status=row["graph_submission_status"],
                    graph_submission_error=row["graph_submission_error"],
                    is_ingested=row["is_ingested"],
                    created_at=row["created_at"],
                    updated_at=row["updated_at"],
                )
            )
        logger.info(f"[GET DOCUMENTS] Fetched {len(documents)} documents.")
        return documents
    except Exception as e:
        logger.error(f"[GET DOCUMENTS] Error fetching documents: {e}")
        connection.rollback()
        raise


def get_document_query(document_id: str) -> Document | None:
    """Return a document by its ID."""
    try:
        cursor.execute("SELECT * FROM documents WHERE id = %s", (document_id,))
        row = cursor.fetchone()
        if row:
            logger.info(f"[GET DOCUMENT] Document found with ID: {document_id}")
            return Document(
                id=row["id"],
                relative_path=row["relative_path"],
                filename=row["file_name"],
                extension=row["extension"],
                content_hash=row["content_hash"],
                size_bytes=row["size_bytes"],
                file_created_at=row["file_created_at"],
                file_modified_at=row["file_modified_at"],
                file_accessed_at=row["file_accessed_at"],
                is_present=row["is_present"],
                parsing_submission_status=row["parsing_submission_status"],
                parsing_submission_error=row["parsing_submission_error"],
                is_parsed=row["is_parsed"],
                graph_submission_status=row["graph_submission_status"],
                graph_submission_error=row["graph_submission_error"],
                is_ingested=row["is_ingested"],
                created_at=row["created_at"],
                updated_at=row["updated_at"],
            )

        logger.info(f"[GET DOCUMENT] No document found with ID: {document_id}")
        return None

    except Exception as e:
        logger.error(
            f"[GET DOCUMENT] Error fetching document: {e}, Document ID: {document_id}"
        )
        connection.rollback()
        raise


##################################################### Parsing Jobs Queries ###############################################
def get_active_parsing_jobs() -> list[dict]:
    """Return the jobs that are still queued, running or in an unknown state."""
    try:
        cursor.execute(
            "SELECT job_id, document_id, status FROM parsing_jobs WHERE status IN ('QUEUED', 'RUNNING', 'UNKNOWN')"
        )
        rows = cursor.fetchall()
        jobs = []
        for row in rows:
            jobs.append(
                {
                    "job_id": row["job_id"],
                    "document_id": row["document_id"],
                    "status": row["status"],
                }
            )
        logger.info(
            f"[GET ACTIVE PARSING JOBS] Fetched {len(jobs)} active parsing jobs."
        )
        return jobs

    except Exception as e:
        logger.error(
            f"[GET ACTIVE PARSING JOBS] Error fetching active parsing jobs: {e}"
        )
        connection.rollback()
        raise


def update_parsing_job_status(job_id: str, job_data: dict) -> bool:
    """Update an active job with new data and return whether a row was changed."""
    try:
        cursor.execute(
            """
            UPDATE parsing_jobs
            SET
                status = %s,
                started_at = COALESCE(%s, started_at),
                finished_at = COALESCE(%s, finished_at),
                waiting_duration = COALESCE(%s, waiting_duration),
                execution_duration = COALESCE(%s, execution_duration),
                content = COALESCE(%s, content),
                silver_relative_path = COALESCE(%s, silver_relative_path),
                error = COALESCE(%s, error)
            WHERE job_id = %s
              AND status IN ('QUEUED', 'RUNNING', 'UNKNOWN')
            """,
            (
                job_data["status"],
                job_data.get("started_at"),
                job_data.get("finished_at"),
                job_data.get("waiting_duration"),
                job_data.get("execution_duration"),
                job_data.get("content"),
                job_data.get("silver_relative_path"),
                job_data.get("error"),
                job_id,
            ),
        )

        updated = cursor.rowcount > 0
        connection.commit()
        return updated

    except Exception:
        logger.exception(
            "[UPDATE PARSING JOBS STATUS] Error updating job %s",
            job_id,
        )
        connection.rollback()
        raise


def get_documents_to_parse() -> list[Document]:
    """Return present documents that have never been submitted for parsing."""
    try:
        cursor.execute("""
                SELECT *
                FROM documents
                WHERE is_parsed = FALSE
                AND parsing_submission_status = 'NOT_SUBMITTED'
                AND is_present = TRUE
                AND content_hash IS NOT NULL
                AND size_bytes > 0
                AND NOT EXISTS (
                    SELECT 1
                    FROM parsing_jobs
                    WHERE parsing_jobs.document_id = documents.id
                )
                """)
        rows = cursor.fetchall()
        documents = []
        for row in rows:
            documents.append(
                Document(
                    id=row["id"],
                    relative_path=row["relative_path"],
                    filename=row["file_name"],
                    extension=row["extension"],
                    content_hash=row["content_hash"],
                    size_bytes=row["size_bytes"],
                    file_created_at=row["file_created_at"],
                    file_modified_at=row["file_modified_at"],
                    file_accessed_at=row["file_accessed_at"],
                    is_present=row["is_present"],
                    parsing_submission_status=row["parsing_submission_status"],
                    parsing_submission_error=row["parsing_submission_error"],
                    graph_submission_status=row["graph_submission_status"],
                    graph_submission_error=row["graph_submission_error"],
                    is_ingested=row["is_ingested"],
                    is_parsed=row["is_parsed"],
                    created_at=row["created_at"],
                    updated_at=row["updated_at"],
                )
            )
        logger.info(
            f"[GET DOCUMENTS TO PARSE] Fetched {len(documents)} documents to parse."
        )
        return documents

    except Exception as e:
        logger.error(f"[GET DOCUMENTS TO PARSE] Error fetching documents to parse: {e}")
        connection.rollback()
        raise


def get_parsed_content_query(content_hash: str, document_id: str) -> str | None:
    """Find a successful parse of another document with the same content."""
    try:
        cursor.execute(
            """
            SELECT j.content
            FROM documents d JOIN jobs j ON j.document_id = d.id
            WHERE d.content_hash = %s AND d.id <> %s
              AND d.is_parsed = TRUE AND j.status = 'COMPLETED'
              AND j.content REGEXP '[^[:space:]]'
            ORDER BY j.finished_at DESC, j.job_id DESC
            LIMIT 1
            """,
            (content_hash, document_id),
        )
        row = cursor.fetchone()
        return row["content"] if row else None
    except Exception:
        logger.exception(
            "[GET PARSED CONTENT] Error fetching content for %s", document_id
        )
        connection.rollback()
        raise


def insert_reused_job_query(
    document: Document, job_id: str, document_path: str, content: str, output_path: str
) -> None:
    """Record the completed job and mark the copy as parsed."""
    try:
        connection.start_transaction()
        cursor.execute(
            """
            UPDATE documents SET is_parsed = TRUE, submission_status = 'SUBMITTED',
                                 submission_error = NULL
            WHERE id = %s AND content_hash = %s AND is_present = TRUE
              AND is_parsed = FALSE AND submission_status = 'NOT_SUBMITTED'
              AND NOT EXISTS (SELECT 1 FROM jobs WHERE document_id = documents.id)
            """,
            (document.id, document.content_hash),
        )
        if not cursor.rowcount:
            connection.rollback()
            return

        cursor.execute(
            """
            INSERT INTO jobs (job_id, document_id, relative_path, status,
                              started_at, finished_at, waiting_duration, execution_duration,
                              content, silver_relative_path)
            VALUES (%s, %s, %s, 'COMPLETED', NOW(), NOW(), 0, 0, %s, %s)
            """,
            (job_id, document.id, document_path, content, output_path),
        )
        connection.commit()
    except Exception:
        logger.exception("[INSERT REUSED JOB] Error saving job for %s", document.id)
        connection.rollback()
        raise


def insert_parsing_job(job_data: dict) -> None:
    """Insert a newly submitted parsing job into the jobs table."""
    try:
        cursor.execute(
            """
            INSERT INTO parsing_jobs (
                job_id,
                document_id,
                submitted_at,
                status,
                relative_path
            )
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                job_data["job_id"],
                job_data["document_id"],
                job_data["submitted_at"],
                job_data["status"],
                job_data["relative_path"],
            ),
        )
        connection.commit()
        logger.info(
            f"[INSERT PARSING JOB] Successfully inserted parsing job: {job_data}"
        )

    except Exception:
        logger.error(f"[INSERT PARSING JOB] Error inserting parsing job: {job_data}")
        connection.rollback()
        raise


def update_document_submission_status(
    document_id: str,
    submission_status: str,
    submission_error: str | None,
) -> None:
    """Update the submission status and error of a document."""
    try:
        cursor.execute(
            """
            UPDATE documents
            SET parsing_submission_status = %s,
                parsing_submission_error = %s
            WHERE id = %s
            """,
            (submission_status, submission_error, document_id),
        )
        connection.commit()
        logger.info(
            f"[UPDATE DOCUMENT SUBMISSION STATUS] Successfully updated submission status for document: {document_id}"
        )

    except Exception:
        logger.error(
            f"[UPDATE DOCUMENT SUBMISSION STATUS] Error updating submission status for document: {document_id}"
        )
        connection.rollback()
        raise


def get_parsing_statuses_query() -> list[tuple]:
    """Return all parsing jobs joined with their document filename, newest first."""
    try:
        cursor.execute("""
            SELECT
                j.job_id,
                j.document_id,
                d.file_name,
                j.status,
                j.submitted_at,
                j.started_at,
                j.finished_at,
                j.waiting_duration,
                j.execution_duration,
                j.error,
                j.silver_relative_path
            FROM parsing_jobs j
            JOIN documents d ON d.id = j.document_id
            ORDER BY j.submitted_at DESC
        """)

        rows = cursor.fetchall()
        logger.info(f"[GET PARSING STATUSES] Fetched {len(rows)} parsing jobs.")
        # Preserve the positional response returned by /parsing_statuses.
        return [tuple(row[column] for column in cursor.column_names) for row in rows]

    except Exception as e:
        logger.error(f"[GET PARSING STATUSES] Error: {e}")
        connection.rollback()
        raise


def update_is_parsed_status() -> None:
    """Mark documents as parsed when they have a completed job with output."""
    try:
        cursor.execute("""
            UPDATE documents d
            SET d.is_parsed = TRUE
            WHERE d.is_parsed = FALSE
              AND EXISTS (
                  SELECT 1
                  FROM parsing_jobs j
                  WHERE j.document_id = d.id
                    AND j.status = 'COMPLETED'
                    AND j.content IS NOT NULL
                    AND j.silver_relative_path IS NOT NULL
              )
            """)
        connection.commit()
        logger.info(
            f"[UPDATE IS PARSED STATUS] Successfully updated {cursor.rowcount} documents."
        )

    except Exception as e:
        logger.error(f"[UPDATE IS PARSED STATUS] Error updating documents: {e}")
        connection.rollback()
        raise


def get_markdown_path_query(document_id: str, job_id: str | None = None) -> str | None:
    """Resolve a completed job's Markdown path without exposing arbitrary files."""
    sql = """
        SELECT silver_relative_path FROM parsing_jobs
        WHERE document_id = %s AND status = 'COMPLETED'
          AND silver_relative_path IS NOT NULL
    """
    parameters = [document_id]
    if job_id is not None:
        sql += " AND job_id = %s"
        parameters.append(job_id)
    sql += " ORDER BY submitted_at DESC, job_id DESC LIMIT 1"
    try:
        cursor.execute(sql, tuple(parameters))
        row = cursor.fetchone()
        return row["silver_relative_path"] if row else None
    except Exception:
        logger.exception("[PREVIEW] Could not read Markdown path")
        connection.rollback()
        raise


##################################################### Graph Jobs Queries ###############################################
def get_graph_statuses_query() -> list[tuple]:
    """Return all graph jobs joined with their document filename, newest first."""
    try:
        cursor.execute("""
            SELECT
                j.job_id,
                j.document_id,
                d.file_name,
                j.job_status,
                j.submitted_at,
                j.started_at,
                j.finished_at,
                j.waiting_duration,
                j.execution_duration,
                j.error,
                j.document_status
            FROM graph_jobs j
            JOIN documents d ON d.id = j.document_id
            ORDER BY j.submitted_at DESC, j.job_id, j.document_id
        """)

        rows = cursor.fetchall()
        logger.info(f"[GET GRAPH STATUSES] Fetched {len(rows)} graph jobs.")
        return [tuple(row[column] for column in cursor.column_names) for row in rows]

    except Exception as e:
        logger.error(f"[GET GRAPH STATUSES] Error: {e}")
        connection.rollback()
        raise


def get_active_graph_jobs() -> list[dict]:
    """Return the jobs that are still queued, running or in an unknown state."""
    try:
        cursor.execute(
            "SELECT DISTINCT job_id FROM graph_jobs WHERE job_status IN ('QUEUED', 'RUNNING', 'UNKNOWN')"
        )
        jobs = cursor.fetchall()
        logger.info(f"[GET ACTIVE GRAPH JOBS] Fetched {len(jobs)} active graph jobs.")
        return jobs

    except Exception as e:
        logger.error(f"[GET ACTIVE GRAPH JOBS] Error fetching active graph jobs: {e}")
        connection.rollback()
        raise


def update_graph_job_status(job_id: str, job_data: dict) -> bool:
    """Update an active job with new data and return whether a row was changed."""
    documents = job_data.get("documents", {})

    try:
        # Expired Redis jobs no longer carry the list of documents.
        if job_data["status"] == "NOT_FOUND":
            cursor.execute(
                """
                UPDATE graph_jobs
                SET job_status = 'NOT_FOUND', error = %s
                WHERE job_id = %s AND job_status IN ('QUEUED', 'RUNNING', 'UNKNOWN')
                """,
                (job_data.get("error"), job_id),
            )
            updated = cursor.rowcount > 0
            connection.commit()
            return updated

        cursor.executemany(
            """
            UPDATE graph_jobs
            SET
                job_status = %s,
                document_status = %s,
                started_at = COALESCE(%s, started_at),
                finished_at = COALESCE(%s, finished_at),
                waiting_duration = COALESCE(%s, waiting_duration),
                execution_duration = COALESCE(%s, execution_duration),
                error = COALESCE(%s, error)
            WHERE job_id = %s
              AND document_id = %s
              AND job_status IN ('QUEUED', 'RUNNING', 'UNKNOWN')
            """,
            [
                (
                    job_data["status"],
                    document["status"],
                    job_data.get("started_at"),
                    job_data.get("finished_at"),
                    job_data.get("waiting_duration"),
                    job_data.get("execution_duration"),
                    job_data.get("error"),
                    job_id,
                    document_id,
                )
                for document_id, document in documents.items()
            ],
        )

        updated = cursor.rowcount > 0
        connection.commit()
        return updated

    except Exception:
        logger.exception(
            "[UPDATE GRAPH JOBS STATUS] Error updating job %s",
            job_id,
        )
        connection.rollback()
        raise


def insert_graph_job(job_data: dict) -> None:
    """Insert a newly submitted graph job for one document into the graph jobs table."""
    try:
        cursor.execute(
            """
            INSERT INTO graph_jobs (
                job_id,
                document_id,
                document_status,
                submitted_at,
                job_status
            )
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                job_data["job_id"],
                job_data["document_id"],
                job_data["document_status"],
                job_data["submitted_at"],
                job_data["status"],
            ),
        )
        connection.commit()
        logger.info(f"[INSERT GRAPH JOB] Successfully inserted graph job: {job_data}")

    except Exception:
        logger.error(f"[INSERT GRAPH JOB] Error inserting graph job: {job_data}")
        connection.rollback()
        raise


def update_document_graph_submission_status(
    document_id: str,
    submission_status: str,
    submission_error: str | None,
) -> None:
    """Update the graph submission status and error of a document."""
    try:
        cursor.execute(
            """
            UPDATE documents
            SET graph_submission_status = %s,
                graph_submission_error = %s
            WHERE id = %s
            """,
            (submission_status, submission_error, document_id),
        )
        connection.commit()
        logger.info(
            f"[UPDATE DOCUMENT GRAPH SUBMISSION STATUS] Successfully updated graph submission status for document: {document_id}"
        )

    except Exception:
        logger.error(
            f"[UPDATE DOCUMENT GRAPH SUBMISSION STATUS] Error updating graph submission status for document: {document_id}"
        )
        connection.rollback()
        raise


def update_ingestion_status(document_id: str) -> bool:
    """Update the ingestion status of a document to 'INGESTED'."""
    try:
        cursor.execute(
            """
            UPDATE documents
            SET is_ingested = TRUE
            WHERE id = %s
            """,
            (document_id,),
        )
        updated = cursor.rowcount > 0
        connection.commit()
        return updated

    except Exception:
        logger.exception(
            "[UPDATE INGESTION STATUS] Error updating ingestion status for document %s",
            document_id,
        )
        connection.rollback()
        raise


def get_documents_to_ingest(batch_size: int = 25) -> list[Document]:
    """Return up to batch_size documents when a batch is ready or parsing is finished."""
    try:
        cursor.execute(
            """
            WITH eligible_documents AS (
                SELECT d.*, p.silver_relative_path
                FROM documents d
                INNER JOIN parsing_jobs p ON p.document_id = d.id
                WHERE d.is_ingested = FALSE
                AND d.graph_submission_status = 'NOT_SUBMITTED'
                AND d.is_present = TRUE
                AND d.is_parsed = TRUE
                AND p.status = 'COMPLETED'
                AND p.silver_relative_path IS NOT NULL
                AND NOT EXISTS (
                    SELECT 1
                    FROM graph_jobs g
                    WHERE g.document_id = d.id
                )
                ORDER BY d.created_at, d.id
                LIMIT %s
            )
            SELECT *
            FROM eligible_documents
            WHERE NOT EXISTS (
                SELECT 1
                FROM graph_jobs
                WHERE job_status IN ('QUEUED', 'RUNNING')
            )
            AND (
                (SELECT COUNT(*) FROM eligible_documents) = %s
                OR (
                    NOT EXISTS (
                        SELECT 1
                        FROM parsing_jobs
                        WHERE status IN ('QUEUED', 'RUNNING')
                    )
                    AND NOT EXISTS (
                        SELECT 1
                        FROM documents d
                        WHERE d.is_parsed = FALSE
                        AND d.parsing_submission_status = 'NOT_SUBMITTED'
                        AND d.is_present = TRUE
                        AND d.content_hash IS NOT NULL
                        AND d.size_bytes > 0
                        AND NOT EXISTS (
                            SELECT 1
                            FROM parsing_jobs p
                            WHERE p.document_id = d.id
                        )
                    )
                )
            )
            ORDER BY created_at, id
        """,
            (batch_size, batch_size),
        )

        rows = cursor.fetchall()
        documents = []

        for row in rows:
            documents.append(
                Document(
                    id=row["id"],
                    relative_path=row["relative_path"],
                    silver_relative_path=row["silver_relative_path"],
                    filename=row["file_name"],
                    extension=row["extension"],
                    content_hash=row["content_hash"],
                    size_bytes=row["size_bytes"],
                    file_created_at=row["file_created_at"],
                    file_modified_at=row["file_modified_at"],
                    file_accessed_at=row["file_accessed_at"],
                    is_present=row["is_present"],
                    parsing_submission_status=row["parsing_submission_status"],
                    parsing_submission_error=row["parsing_submission_error"],
                    is_parsed=row["is_parsed"],
                    graph_submission_status=row["graph_submission_status"],
                    graph_submission_error=row["graph_submission_error"],
                    is_ingested=row["is_ingested"],
                    created_at=row["created_at"],
                    updated_at=row["updated_at"],
                )
            )

        logger.info(
            f"[GET DOCUMENTS TO INGEST] Fetched {len(documents)} documents to ingest."
        )
        return documents

    except Exception as e:
        logger.error(
            f"[GET DOCUMENTS TO INGEST] Error fetching documents to ingest: {e}"
        )
        connection.rollback()
        raise

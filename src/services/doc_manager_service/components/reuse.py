"""Reuse completed parses before handing new documents to the parser."""

import logging
from pathlib import Path
from uuid import uuid4

from models.document import Document

logger = logging.getLogger(__name__)


def documents_to_submit(
    documents: list[Document], data_dir: Path, connection
) -> list[Document]:
    """Keep one submission per new hash. Recheck pending copies on the next scan."""
    groups = {}
    for document in documents:
        groups.setdefault(document.content_hash, []).append(document)

    submissions = []
    with connection.cursor() as cursor:
        for content_hash, copies in groups.items():
            cursor.execute(
                """
                SELECT j.status, j.content
                FROM documents d JOIN jobs j ON j.document_id = d.id
                WHERE d.content_hash = %s AND d.id <> %s
                  AND (
                    (j.status = 'COMPLETED' AND j.content REGEXP '[^[:space:]]')
                    OR j.status IN ('QUEUED', 'RUNNING')
                  )
                ORDER BY (j.status = 'COMPLETED') DESC, j.finished_at DESC, j.job_id DESC
                LIMIT 1
                """,
                (content_hash, copies[0].id),
            )
            match = cursor.fetchone()
            if not match:
                submissions.append(copies[0])
                continue
            status, content = match
            if status != "COMPLETED":
                continue

            for document in copies:
                try:
                    _reuse_result(connection, cursor, document, data_dir, content)
                except (OSError, ValueError):
                    logger.exception(
                        "Could not save Markdown for %s. Will retry next scan.",
                        document.id,
                    )

    return submissions


def _reuse_result(connection, cursor, document, data_dir, content):
    """Give the copy its own job and file, even if the original has moved."""
    relative = Path(document.relative_path)
    silver = data_dir / "silver"
    output = silver / relative.with_suffix(".md")
    if (
        relative.is_absolute()
        or ".." in relative.parts
        or not output.resolve().is_relative_to(data_dir.resolve() / "silver")
    ):
        raise ValueError("Invalid Markdown destination")

    output.parent.mkdir(parents=True, exist_ok=True)
    job_id = f"reuse-{uuid4()}"
    temporary = output.with_name(f".{job_id}.tmp")
    connection.start_transaction()
    try:
        # Claim only a still-pending document, even if two scans overlap.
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
            (
                job_id,
                document.id,
                str(data_dir / "bronze" / relative),
                content,
                str(output),
            ),
        )
        temporary.write_text(content, encoding="utf-8")
        temporary.replace(output)
        connection.commit()
    except Exception:
        connection.rollback()
        temporary.unlink(missing_ok=True)
        raise

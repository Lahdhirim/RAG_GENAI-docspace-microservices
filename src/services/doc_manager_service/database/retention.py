"""Archive missing documents and their last successful result before deleting live rows."""

import logging

logger = logging.getLogger("database")


def archive_expired_documents(connection):
    """Lock a bounded batch so a restore or a second worker can't race the archive."""
    connection.start_transaction()
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT id FROM documents
                WHERE is_present = FALSE
                  AND missing_since < CURRENT_TIMESTAMP(6) - INTERVAL 7 DAY
                ORDER BY missing_since, id LIMIT 100 FOR UPDATE
            """)
            expired = cursor.fetchall()
            for (document_id,) in expired:
                cursor.execute(
                    """
                    INSERT INTO deleted_documents (
                        document_id, relative_path, file_name, extension, content_hash,
                        size_bytes, file_created_at, file_modified_at, file_accessed_at,
                        created_at, missing_since, content, cleanup_pending
                    )
                    SELECT d.id, d.relative_path, d.file_name, d.extension, d.content_hash,
                           d.size_bytes, d.file_created_at, d.file_modified_at, d.file_accessed_at,
                           d.created_at, d.missing_since,
                           (SELECT j.content FROM jobs j
                            WHERE j.document_id = d.id AND j.status = 'COMPLETED'
                              AND j.content IS NOT NULL
                            ORDER BY j.submitted_at DESC, j.job_id DESC LIMIT 1),
                           EXISTS (SELECT 1 FROM jobs j WHERE j.document_id = d.id
                                   AND j.silver_relative_path IS NOT NULL)
                    FROM documents d WHERE d.id = %s
                    """,
                    (document_id,),
                )
                cursor.execute(
                    "DELETE FROM jobs WHERE document_id = %s", (document_id,)
                )
                cursor.execute("DELETE FROM documents WHERE id = %s", (document_id,))
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    if expired:
        logger.info("Archived %d missing documents", len(expired))

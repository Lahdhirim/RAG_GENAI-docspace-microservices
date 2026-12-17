"""Clean up Markdown only after its archive has committed."""

import logging
from pathlib import Path

from database.retention import archive_expired_documents

logger = logging.getLogger("database")


def _remove_output(cursor, silver: Path, relative_path: str):
    # The parser mirrors the input tree. Never unlink an arbitrary path from a job.
    relative = Path(relative_path)
    output = silver / relative.with_suffix(".md")
    if relative.is_absolute() or ".." in relative.parts or output.resolve() != output:
        logger.warning("Skipping unsafe Markdown path %s", output)
        return

    cursor.execute(
        "SELECT EXISTS(SELECT 1 FROM jobs WHERE silver_relative_path = %s)",
        (str(output),),
    )
    if not cursor.fetchone()[0]:
        output.unlink(missing_ok=True)


def purge_missing_documents(connection, data_dir: Path):
    """Retry file cleanup on the next cycle if the shared volume is unavailable."""
    archive_expired_documents(connection)
    silver = data_dir.resolve() / "silver"
    with connection.cursor() as cursor:
        # Keep cleanup pending while a replacement at this path owns the file,
        # including replacements whose parsing has not completed yet.
        cursor.execute("""
            SELECT a.archive_id, a.relative_path FROM deleted_documents a
            WHERE a.cleanup_pending = TRUE
              AND NOT EXISTS (SELECT 1 FROM documents d WHERE d.relative_path = a.relative_path)
        """)
        for archive_id, relative_path in cursor.fetchall():
            try:
                _remove_output(cursor, silver, relative_path)
            except OSError:
                logger.exception("Could not remove Markdown for archive %s", archive_id)
                continue
            cursor.execute(
                "UPDATE deleted_documents SET cleanup_pending = FALSE WHERE archive_id = %s",
                (archive_id,),
            )

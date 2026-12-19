import mysql.connector
from utils.logger import create_logger

from config import MYSQL_CONFIG

logger = create_logger("database", "logs/database.log")

logger.info("[CONNECTION] Connecting to database host: %s", MYSQL_CONFIG["host"])
connection = mysql.connector.connect(**MYSQL_CONFIG)

if connection.is_connected():
    logger.info("[CONNECTION] Connection to the database was successful.")
    cursor = connection.cursor()
    cursor.execute("SELECT DATABASE()")
    record = cursor.fetchone()
    logger.info("[CONNECTION] You're connected to database: %s", record)
else:
    logger.error("[CONNECTION] Failed to connect to the database.")
    connection.close()


def search_parsed_content(phrase: str, document_id: str | None) -> list[dict]:
    """Get the first matching passage from up to five completed parses."""
    with mysql.connector.connect(**MYSQL_CONFIG) as db:
        with db.cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT d.id, d.file_name, d.relative_path,
                       SUBSTRING(p.content, GREATEST(1, LOCATE(%s, p.content) - 200), 600) AS excerpt
                FROM documents d
                JOIN parsing_jobs p ON p.document_id = d.id
                WHERE d.is_present = TRUE AND d.is_parsed = TRUE
                  AND p.status = 'COMPLETED'
                  AND (%s IS NULL OR d.id = %s)
                  AND LOCATE(%s, p.content) > 0
                ORDER BY d.created_at DESC, d.id, p.job_id
                LIMIT 5
                """,
                (phrase, document_id, document_id, phrase),
            )
            return cursor.fetchall()

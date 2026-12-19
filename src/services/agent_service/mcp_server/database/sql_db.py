import mysql.connector
from utils.logger import create_logger

from config import MYSQL_CONFIG

logger = create_logger("SQL_database", "logs/sql_database.log")

# Establish a persistent MySQL connection
logger.info("[CONNECTION] Connecting to database host: %s", MYSQL_CONFIG["host"])
connection = mysql.connector.connect(**MYSQL_CONFIG)
if connection.is_connected():
    logger.info("[CONNECTION] Connection to the database was successful.")
else:
    logger.error("[CONNECTION] Failed to connect to the database.")
    connection.close()
    raise ConnectionError("Failed to connect to the database.")


def query_sql(query: str) -> list[dict]:
    """Run a read-only SQL query on the Docspace MySQL database."""
    logger.info("[QUERY] Executing SQL query: %s", query)
    connection.start_transaction(readonly=True)
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(query)
        return cursor.fetchall()
    except mysql.connector.Error as e:
        logger.error("[QUERY] Failed to execute query: %s", e)
        raise
    finally:
        connection.rollback()


def get_sql_schema() -> list[dict]:
    """List the tables and columns of the Docspace MySQL database."""
    logger.info("[SCHEMA] Retrieving SQL schema.")
    return query_sql("""
        SELECT table_name, column_name, column_type
        FROM information_schema.columns
        WHERE table_schema = DATABASE()
        ORDER BY table_name, ordinal_position
    """)

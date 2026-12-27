import mysql.connector
from mysql.connector.pooling import MySQLConnectionPool
from utils.logger import create_logger

from config import MYSQL_CONFIG

logger = create_logger("SQL_database", "logs/sql_database.log")


# TODO: Create a user in the MySQL database with SELECT privileges for read-only access
# Initialize MySQL connection pool for concurrent access
logger.info("[CONNECTION] Connecting to database host: %s", MYSQL_CONFIG["host"])
pool = MySQLConnectionPool(pool_name="docspace", **MYSQL_CONFIG)
logger.info("[CONNECTION] MySQL pool ready with %s connections.", pool.pool_size)


def query_sql(query: str) -> list[dict]:
    """
    Run a read-only SQL query on the Docspace MySQL database.

    Use this tool to retrieve document metadata, file availability,
    parsing statuses, ingestion statuses, job history, and statistics.

    Args:
        query (str): A valid read-only MySQL query.

    Returns:
        list[dict]: Query results, with one dictionary per row.
    """
    logger.info("[QUERY] Executing SQL query: %s", query)
    try:
        with pool.get_connection() as connection:
            connection.start_transaction(readonly=True)
            try:
                with connection.cursor(dictionary=True) as cursor:
                    cursor.execute(query)
                    return cursor.fetchall()
            finally:
                connection.rollback()
    except mysql.connector.Error as e:
        logger.error("[QUERY] Failed to execute query: %s", e)
        raise


def get_sql_schema() -> list[dict]:
    """
    Retrieve the schema of the Docspace MySQL database.

    Use this tool to discover available tables, column names,
    and column types before constructing SQL queries.

    Args:
        None.

    Returns:
        list[dict]: One dictionary per database column containing:
            - table_name (str): Name of the table.
            - column_name (str): Name of the column.
            - column_type (str): MySQL data type of the column.
    """
    logger.info("[SCHEMA] Retrieving SQL schema.")
    return query_sql("""
        SELECT table_name, column_name, column_type
        FROM information_schema.columns
        WHERE table_schema = DATABASE()
        ORDER BY table_name, ordinal_position
    """)

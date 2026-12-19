import mysql.connector

from config import MYSQL_CONFIG


def fetch_rows(query: str) -> list[dict]:
    """Run each request in its own read-only transaction."""
    with mysql.connector.connect(**MYSQL_CONFIG) as connection:
        connection.start_transaction(readonly=True)
        with connection.cursor(dictionary=True) as cursor:
            cursor.execute(query)
            rows = cursor.fetchmany(101)
            if len(rows) > 100:
                connection.close()
                raise ValueError(
                    "Too many rows. Aggregate the results or use LIMIT 100."
                )
            return rows


def fetch_schema() -> list[dict]:
    """Describe the three Docspace tables and their foreign keys."""
    return fetch_rows("""
        SELECT c.TABLE_NAME AS table_name, c.COLUMN_NAME AS column_name,
               c.COLUMN_TYPE AS column_type, c.COLUMN_KEY AS column_key,
               k.REFERENCED_TABLE_NAME AS referenced_table,
               k.REFERENCED_COLUMN_NAME AS referenced_column
        FROM information_schema.COLUMNS c
        LEFT JOIN information_schema.KEY_COLUMN_USAGE k
            ON k.TABLE_SCHEMA = c.TABLE_SCHEMA AND k.TABLE_NAME = c.TABLE_NAME
            AND k.COLUMN_NAME = c.COLUMN_NAME AND k.REFERENCED_TABLE_NAME IS NOT NULL
        WHERE c.TABLE_SCHEMA = DATABASE()
          AND c.TABLE_NAME IN ('documents', 'parsing_jobs', 'graph_jobs')
        ORDER BY c.TABLE_NAME, c.ORDINAL_POSITION
        """)

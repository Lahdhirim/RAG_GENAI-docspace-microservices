from database.sql_db import fetch_rows, fetch_schema
from sqlglot import exp, parse

TABLES = {"documents", "parsing_jobs", "graph_jobs"}


def get_sql_schema() -> list[dict]:
    """List Docspace tables, columns, MySQL types, keys and foreign key targets."""
    return fetch_schema()


def query_sql(query: str) -> list[dict]:
    """Run one MySQL SELECT on documents, parsing_jobs or graph_jobs. Return at most 100 rows."""
    statements = parse(query, read="mysql")
    if len(statements) != 1 or not isinstance(statements[0], exp.Select):
        raise ValueError("Use a single SELECT statement.")

    statement = statements[0]
    tables = list(statement.find_all(exp.Table))
    if not tables or any(t.db or t.catalog or t.name not in TABLES for t in tables):
        raise ValueError("Use only documents, parsing_jobs and graph_jobs.")

    if statement.find(exp.Into, exp.Lock, exp.Anonymous, exp.Parameter):
        raise ValueError("Use a read-only SELECT with standard SQL functions.")

    return fetch_rows(statement.sql(dialect="mysql", comments=False))

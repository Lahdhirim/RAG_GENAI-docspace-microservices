from database.graph_db import driver
from database.sql_db import connection, search_parsed_content
from fastmcp import FastMCP
from utils.logger import create_logger

logger = create_logger("server", "logs/server.log")
mcp = FastMCP("docspace")

cursor = connection.cursor(dictionary=True)


@mcp.tool
def query_sql(query: str) -> str:
    """Run a read-only MySQL SELECT on documents, parsing_jobs or graph_jobs. Limit detail rows."""
    try:
        cursor.execute(query)
        result = cursor.fetchall()
        return str(result)
    except Exception as e:
        logger.error(f"Error executing query: {e}")
        return f"Error executing query: {e}"


@mcp.tool
def search_document_text(phrase: str, document_id: str | None = None) -> list[dict]:
    """Find a literal phrase in parsed Markdown of present documents, optionally by MySQL ID.

    Returns up to five matches with file paths and an excerpt of up to 600 characters per parse.
    """
    phrase = phrase.strip()
    if not 1 <= len(phrase) <= 200:
        raise ValueError("Provide a search phrase of 1 to 200 characters.")
    return search_parsed_content(phrase, document_id)


@mcp.tool
def query_graph(query: str) -> str:
    """Run read-only Cypher on the Cognee graph for entities, relationships and source chunks."""
    try:
        with driver.session() as session:
            result = session.run(query)
            return str(result.data())

    except Exception as e:
        logger.error(f"Error executing Cypher query: {e}")
        return f"Error executing Cypher query: {e}"


if __name__ == "__main__":
    mcp.run(transport="stdio")

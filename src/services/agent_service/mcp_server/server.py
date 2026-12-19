from database.graph_db import driver
from database.sql_db import connection
from fastmcp import FastMCP
from utils.logger import create_logger

logger = create_logger("server", "logs/server.log")
mcp = FastMCP("docspace")

cursor = connection.cursor(dictionary=True)


@mcp.tool
def query_sql(query: str) -> str:
    """Query the documents SQL database using the provided query and return the result as a string."""
    try:
        cursor.execute(query)
        result = cursor.fetchall()
        return str(result)
    except Exception as e:
        logger.error(f"Error executing query: {e}")
        return f"Error executing query: {e}"


@mcp.tool
def query_graph(query: str) -> str:
    """Query the Neo4j Knowledge graph database using a Cypher query."""
    try:
        with driver.session() as session:
            result = session.run(query)
            return str(result.data())

    except Exception as e:
        logger.error(f"Error executing Cypher query: {e}")
        return f"Error executing Cypher query: {e}"


if __name__ == "__main__":
    mcp.run(transport="stdio")

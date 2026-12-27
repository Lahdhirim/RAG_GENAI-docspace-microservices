from database.neo4j_db import get_graph_schema, query_graph
from database.sql_db import get_sql_schema, query_sql
from fastmcp import FastMCP
from tools.cognee_tools import query_cognee, search_cognee

mcp = FastMCP("docspace")

mcp.tool(get_sql_schema)
mcp.tool(query_sql)
mcp.tool(get_graph_schema)
mcp.tool(query_graph)
mcp.tool(query_cognee)
mcp.tool(search_cognee)


if __name__ == "__main__":
    mcp.run(transport="stdio")

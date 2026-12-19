from fastmcp import FastMCP
from tools.graph_tools import (
    find_entity,
    get_entity_neighbors,
    get_graph_schema,
    query_graph,
)
from tools.sql_tools import get_sql_schema, query_sql

mcp = FastMCP("docspace")

mcp.tool(get_sql_schema)
mcp.tool(query_sql)
mcp.tool(get_graph_schema)
mcp.tool(find_entity)
mcp.tool(get_entity_neighbors)
mcp.tool(query_graph)


if __name__ == "__main__":
    mcp.run(transport="stdio")

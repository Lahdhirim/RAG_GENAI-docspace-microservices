from fastmcp import FastMCP

mcp = FastMCP("docspace")


@mcp.tool
def sayhello() -> str:
    """Say hello."""
    return "Hello! My name is Docspace Agent."


if __name__ == "__main__":
    mcp.run(transport="stdio")

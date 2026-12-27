import requests
from neo4j import GraphDatabase
from utils.logger import create_logger

from config import GRAPH_SERVICE_URL, NEO4J_CONFIG

logger = create_logger("graph_database", "logs/graph_database.log")

# Establish a persistent Neo4j connection
logger.info(
    "[CONNECTION] Connecting to Neo4j: %s",
    NEO4J_CONFIG["uri"],
)
driver = GraphDatabase.driver(
    NEO4J_CONFIG["uri"],
    auth=(
        NEO4J_CONFIG["user"],
        NEO4J_CONFIG["password"],
    ),
)
try:
    driver.verify_connectivity()
    logger.info("[CONNECTION] Connection to Neo4j is successful.")

except Exception as e:
    logger.error("[CONNECTION] Failed to connect to Neo4j: %s", e)
    driver.close()
    raise ConnectionError("Failed to connect to Neo4j.")


def query_graph(query: str) -> list[dict]:
    """
    Run a read-only Cypher query on the Neo4j knowledge graph.

    Use this tool to explore entities, properties, relationships,
    and structured knowledge extracted from documents.

    Args:
        query (str): A valid read-only Cypher query.

    Returns:
        list[dict]: Query results, with one dictionary per record.
    """
    logger.info("[QUERY] Executing Cypher query: %s", query)
    with driver.session() as session:
        return session.execute_read(lambda tx: [row.data() for row in tx.run(query)])


def get_graph_schema() -> list[dict]:
    """
    Retrieve the structural schema of the Neo4j knowledge graph.

    Use this tool to discover node labels and relationship types
    before constructing Cypher queries.

    Args:
        None.

    Returns:
        list[dict]: Graph schema visualization records containing
        nodes representing labels and relationships connecting them.
    """
    logger.info("[SCHEMA] Retrieving graph schema.")
    return query_graph("CALL db.schema.visualization()")


def query_cognee(query: str) -> dict:
    """
    Search the knowledge extracted from documents through the Cognee API.

    Use this tool to retrieve relevant knowledge for natural language
    questions without manually constructing Cypher queries.

    Args:
        query (str): A natural language question about the knowledge extracted from documents in english.

    Returns:
        dict: A dictionary containing:
            - results: Knowledge retrieved by the Cognee API.
            - error: API message or error description.
    """

    logger.info("[QUERY COGNEE] Executing query: %s", query)
    try:
        response = requests.get(
            f"{GRAPH_SERVICE_URL}/query",
            params={"query": query},
            timeout=30,
        )
        response.raise_for_status()
        results, message = response.json().get("results", []), response.json().get(
            "error", "No message returned from Cognee API."
        )
        if not results:
            logger.warning("[QUERY COGNEE] No results found for query: %s", query)
            return {"results": [], "error": "No results found for query."}

        logger.info("[QUERY COGNEE] Found results for query: %s", query)
        return {"results": results, "error": message}

    except Exception as e:
        logger.error("[QUERY COGNEE] Failed to query Cognee: %s", e)
        return {"results": [], "error": str(e)}


def search_cognee(text: str, top_k: int = 10) -> dict:
    """
    Search documents in the Cognee dataset based on text similarity.

    Args:
        text (str): The text query to search for in english.
        top_k (int, optional): The maximum number of results to return. Defaults to 10.

    Returns:
        dict: A dictionary containing:
            - results: Search results from the Cognee API.
            - error: API message or error description.
    """
    logger.info(
        "[SEARCH COGNEE] Executing search with text: %s and top_k: %d", text, top_k
    )
    try:
        response = requests.get(
            f"{GRAPH_SERVICE_URL}/search",
            params={"text": text, "top_k": top_k},
            timeout=30,
        )
        response.raise_for_status()
        results, message = response.json().get("results", []), response.json().get(
            "error", "No message returned from Cognee API."
        )
        if not results:
            logger.warning("[SEARCH COGNEE] No results found for text: %s", text)
            return {"results": [], "error": "No results found for query."}

        logger.info("[SEARCH COGNEE] Found results for text: %s", text)
        return {"results": results, "error": message}

    except Exception as e:
        logger.error("[SEARCH COGNEE] Failed to search Cognee: %s", e)
        return {"results": [], "error": str(e)}

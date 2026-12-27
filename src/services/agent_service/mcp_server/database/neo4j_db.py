from neo4j import GraphDatabase
from utils.logger import create_logger

from config import NEO4J_CONFIG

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

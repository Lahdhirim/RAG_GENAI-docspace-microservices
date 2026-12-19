from neo4j import GraphDatabase
from utils.logger import create_logger

from config import NEO4J_CONFIG

logger = create_logger("graph_database", "logs/graph_database.log")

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
    raise

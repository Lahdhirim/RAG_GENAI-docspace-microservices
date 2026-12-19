from neo4j import READ_ACCESS, GraphDatabase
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


def fetch_graph(query: str, *, check_plan: bool = False, **parameters) -> list[dict]:
    """Read graph data without committing a transaction."""
    with driver.session(default_access_mode=READ_ACCESS) as session:
        with session.begin_transaction(timeout=15) as tx:
            if check_plan:
                plan = tx.run("EXPLAIN " + query).consume()
                if plan.query_type != "r":
                    raise ValueError("Only read-only graph queries are allowed.")
            rows = tx.run(query, **parameters).fetch(101)
            tx.rollback()
            if len(rows) > 100:
                raise ValueError(
                    "Too many rows. Aggregate the results or use LIMIT 100."
                )
            return [row.data() for row in rows]


def fetch_graph_schema() -> dict:
    """Group live property names by node labels and relationship types."""
    nodes = fetch_graph("""
        CALL db.schema.nodeTypeProperties() YIELD nodeLabels, propertyName
        RETURN nodeLabels AS labels, collect(DISTINCT propertyName) AS properties
        """)
    relationships = fetch_graph("""
        CALL db.schema.relTypeProperties() YIELD relType, propertyName
        WITH relType, collect(DISTINCT propertyName) AS properties
        RETURN collect({type: substring(relType, 2, size(relType) - 3),
                        properties: properties}) AS relationships
        """)
    return {"nodes": nodes, "relationships": relationships[0]["relationships"]}


def fetch_entities(name: str) -> list[dict]:
    """Look up Cognee entities, ranking exact matches first."""
    return fetch_graph(
        """
        MATCH (e:Entity)
        WHERE toLower(e.name) CONTAINS toLower($name)
        RETURN e.id AS id, e.name AS name, left(e.description, 300) AS description
        ORDER BY toLower(e.name) = toLower($name) DESC, e.name, e.id
        LIMIT 10
        """,
        name=name,
    )


def fetch_neighbors(entity_id: str) -> list[dict]:
    """Return one-hop connections using the Cognee ID and original edge direction."""
    return fetch_graph(
        """
        MATCH (e:Entity {id: $entity_id})-[r]-(other)
        RETURN other.id AS id, other.name AS name, other.type AS node_type,
               type(r) AS relationship,
               CASE WHEN startNode(r) = e THEN 'outgoing' ELSE 'incoming' END AS direction
        ORDER BY other:Entity DESC, relationship, name, id
        LIMIT 25
        """,
        entity_id=entity_id,
    )

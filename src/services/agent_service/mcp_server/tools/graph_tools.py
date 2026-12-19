import re

from database.graph_db import (
    fetch_entities,
    fetch_graph,
    fetch_graph_schema,
    fetch_neighbors,
)


def get_graph_schema() -> dict:
    """List Neo4j node labels, relationship types and their property names."""
    return fetch_graph_schema()


def find_entity(name: str) -> list[dict]:
    """Find up to 10 Cognee entities by full or partial name, ignoring case."""
    if not name.strip():
        raise ValueError("Provide an entity name.")
    return fetch_entities(name.strip())


def get_entity_neighbors(entity_id: str) -> list[dict]:
    """Get up to 25 incoming and outgoing links for a Cognee ID returned by find_entity."""
    return fetch_neighbors(entity_id)


def query_graph(query: str) -> list[dict]:
    """Run a read-only Cypher MATCH query. Return at most 100 rows."""
    if not re.match(r"\s*MATCH\b", query, re.I) or re.search(
        r"\b(CALL|LOAD|apoc|gds)\b|\\u", query, re.I
    ):
        raise ValueError("Use MATCH without procedures, plugins or external imports.")

    return fetch_graph(query, check_plan=True)

---
name: graph-exploration
description: Use Neo4j to identify business entities, explore their relationships and answer domain questions.
---

1. Use `find_entity` with a name or part of it. It returns up to 10 candidates, exact matches first. Check descriptions before picking an ID. Ask for clarification if needed.
2. Pass the Cognee ID to `get_entity_neighbors`. It returns up to 25 links. An outgoing link starts at the selected entity. An incoming link ends there.
3. For a specific relationship, a total or a wider search, use `get_graph_schema` to check the available labels, properties and relationship types. Then use `query_graph` with a single MATCH query and up to 100 result rows.

Example — which entities does a company own? Use the actual ID and relationship type from the graph.

```cypher
MATCH (company:Entity {id: 'company-id'})-[:owns]->(other:Entity)
RETURN DISTINCT other.name AS company_name
LIMIT 25
```

If Acme owns Beta, the same edge says Beta is owned by Acme. Keep that direction in the answer.
A shared source or common neighbor alone does not establish a direct business relationship.
Never use a MySQL document ID as a Cognee entity ID or count a limited list as a total.

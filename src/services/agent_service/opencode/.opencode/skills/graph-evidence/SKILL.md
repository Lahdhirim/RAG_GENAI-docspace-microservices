---
name: graph-evidence
description: Trace Cognee entities and relationships in Neo4j to passages in the original documents.
---

Use `query_graph` for discovery. Check the live node types and relationship names
before relying on a pattern. Sample a few edges first.

```cypher
MATCH (a)-[r]->(b)
RETURN a.type, type(r), b.type, keys(r)
LIMIT 10
```

Cognee can store a relationship name as an edge property. Inspect the returned
keys and check direction. Start with one hop and a specific entity. If the
graph uses these types, trace a mention back to a source.

```cypher
MATCH (e)<-[mention]-(c)-[source]->(d)
WHERE e.type = 'Entity' AND toLower(e.name) = 'azure'
  AND c.type = 'DocumentChunk' AND d.type = 'TextDocument'
RETURN d.name, c.chunk_index, left(c.text, 600) AS passage
LIMIT 5
```

Replace the example entity with the requested one. Check what the passage actually
says about both entities. A shared chunk alone only establishes co-occurrence.

Use `search_document_text` with a distinctive phrase from the passage to recover
the MySQL file path. Compare `parsing_jobs.silver_relative_path` when needed.
Cognee IDs and MySQL document IDs are separate. If the source is ambiguous,
report the graph finding as unverified. Never cite a chunk index as a page.

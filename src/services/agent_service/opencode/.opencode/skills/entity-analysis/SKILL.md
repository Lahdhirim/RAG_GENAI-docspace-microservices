---
name: entity-analysis
description: Explain how entities or concepts are connected and check those connections against the source text.
---

## What does the connection mean?

Start with the names and terms in the question. An `Entity` can have a description and links to an `EntityType`. Context can distinguish similar names or reveal different names for the same thing.

In Neo4j, the schema shows which patterns are possible. A small sample of nodes can reveal the property names available for a Cypher query. Follow the direction of each relationship. When counting entities, distinguish unique matches from repeated mentions.

A Cognee passage can clarify what a link means, when it applies and whether the author qualified it. Links through `DocumentChunk` or `TextDocument` can help locate the source.

Explain the connection in the user's terms. If two entities share only an indirect link, name the intermediary. Avoid inferring causation from a shared mention.

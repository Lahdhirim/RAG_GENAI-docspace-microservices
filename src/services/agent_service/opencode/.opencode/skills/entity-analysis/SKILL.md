---
name: entity-analysis
description: Investigate business relationships, shared dependencies and exposure by connecting entities with the passages that explain their roles.
---

## What does the connection mean?

For “Which products are exposed to the same supplier?”, establish what counts as exposure. A supplier, a distributor and a company mentioned alongside the product play different roles.

- An `Entity` can have a name, description and links to an `EntityType`. Resolve aliases against these details. Keep similarly named businesses separate until the context links them.
- In Neo4j, check unfamiliar labels and relationship types against the schema. A small sample of matching nodes can reveal the actual property names. Links through `DocumentChunk` or `TextDocument` can lead back to a source. Follow the direction of the relationship and count distinct products, not repeated mentions.
- In Cognee, a question about a supplier can reveal a product name worth tracing. A passage about that product can qualify a graph match with a contract date, a region or a backup supplier.

Explain the shortest supported connection in plain language. For instance, two products may share a supplier while only one depends on it exclusively. If exclusivity is unknown, describe the shared dependency and leave the size of the risk open.

---
name: business-analysis
description: Research a question, explore relationships between entities and draw conclusions from documents and public sources.
---

# Business analysis

If a missing detail would change the answer, ask a focused question. For example, “Which two versions should I compare?” Otherwise, start with what the user has already told you.

## Research the question

Follow the most useful leads in any order. A single passage may be enough.

- **Cognee** — Ask `docspace_query_cognee` a focused question in English. Identify the main claims, entities and dates worth checking.
- **Document passages** — Search for relevant chunks with `docspace_search_cognee`. Try one short English phrase per idea. Refine the search with terms from the passages and look for exceptions or conflicting evidence.
- **Neo4j** — Inspect unfamiliar labels and relationship types with `docspace_get_graph_schema`. Explore the entities with read-only Cypher through `docspace_query_graph`. Check the direction of each link, compare their connections and follow relevant intermediaries.
- **Web** — Look up missing or outdated public facts unless the user asked to stay within their documents. Keep private details out of searches. Check the original source and its date.

For example, if two entities share a connection, search Cognee for passages about each of them and the intermediary. Check whether the relationships have the same meaning and apply to the same period. A shared connection alone does not establish a direct relationship.

## Explain the findings

Lead with the conclusion in the user's language. Explain what the documents establish, what the web adds and what you infer. If sources disagree, compare their dates and scope. Flag what remains uncertain.

Cite the file or passage when identifiable. Give the name and full URL of each web source alongside the claim it supports. If the answer relies entirely on the web, say so. Give recommendations only when requested.

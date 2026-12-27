import requests
from utils.logger import create_logger

from config import GRAPH_SERVICE_URL

logger = create_logger("cognee_tools", "logs/cognee_tools.log")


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

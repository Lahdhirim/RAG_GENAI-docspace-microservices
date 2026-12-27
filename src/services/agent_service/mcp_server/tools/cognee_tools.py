import requests
from utils.logger import create_logger

from config import GRAPH_SERVICE_URL

logger = create_logger("cognee_tools", "logs/cognee_tools.log")


def search_cognee(text: str, top_k: int = 10) -> dict:
    """
    Search documents in the Cognee dataset based on text similarity.

    Args:
        text (str): A short search phrase in the language of the documents.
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

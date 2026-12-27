import requests
from utils.logger import create_logger

from config import GRAPH_SERVICE_URL

logger = create_logger("cognee_tools", "logs/cognee_tools.log")


def query_cognee(query: str) -> dict:
    """
    Ask a natural-language question about the Docspace collection.

    Cognee interprets the question against knowledge extracted from documents.
    Results can identify facts or entities worth checking in source passages.

    Args:
        query (str): A question in English, including relevant names and dates.

    Returns:
        dict: A dictionary containing:
            - results: Matches for the question, which may omit the original wording.
            - error: "No error." on success, otherwise a diagnostic message.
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
    Find document passages similar in meaning to a phrase or topic.

    Matches can provide the wording, figures and caveats behind a claim.
    Several passages may come from the same document.

    Args:
        text (str): An English search phrase with distinctive terms or names.
        top_k (int, optional): Maximum number of passages. Defaults to 10.

    Returns:
        dict: A dictionary containing:
            - results: Matching text chunks, possibly from several documents.
            - error: "No error." on success, otherwise a diagnostic message.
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

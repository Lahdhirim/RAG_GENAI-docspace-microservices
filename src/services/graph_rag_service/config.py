from dotenv import load_dotenv
from utils.config import load_config


def initialize_config() -> dict:
    """Initialize and return the selected configuration for the graph_rag service."""
    load_dotenv()
    settings = load_config("graph_rag")
    return settings


settings = initialize_config()
REDIS_URL = settings.get("redis_url")

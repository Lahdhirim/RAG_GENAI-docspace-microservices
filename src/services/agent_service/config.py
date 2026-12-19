from dotenv import load_dotenv
from utils.config import load_config


def initialize_config() -> dict:
    """Initialize and return the selected configuration for the agent service."""
    load_dotenv()
    settings = load_config("agent")
    return settings


settings = initialize_config()
MYSQL_CONFIG = settings.get("mysql")
NEO4J_CONFIG = settings.get("Neo4j")

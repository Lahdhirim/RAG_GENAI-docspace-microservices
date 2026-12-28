from pathlib import Path

from dotenv import load_dotenv
from utils.config import load_config


def initialize_config() -> dict:
    """Initialize and return the selected configuration for the document manager service."""
    load_dotenv()
    settings = load_config("document_manager")
    return settings


settings = initialize_config()
DATA_DIR = Path(settings.get("data_dir"))
PARSER_SERVICE_URL = settings.get("parser_service_url")
GRAPH_SERVICE_URL = settings.get("graph_service_url")
# TODO: Separe parameters from infra configuration
GRAPH_INGESTION_BATCH_SIZE = settings.get("graph_ingestion_batch_size")
MYSQL_CONFIG = settings.get("mysql")

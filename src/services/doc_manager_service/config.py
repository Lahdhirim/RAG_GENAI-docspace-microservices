from pathlib import Path

from dotenv import load_dotenv
from utils.config import load_config


def initialize_config() -> dict:
    """Initialize Document Manager from the selected configuration file."""
    load_dotenv()
    settings = load_config("document_manager")
    settings["data_dir"] = Path(settings["data_dir"]).resolve()
    settings["parser_service_url"] = settings["parser_service_url"].rstrip("/")
    return settings


settings = initialize_config()
DATA_DIR = settings["data_dir"]
PARSER_SERVICE_URL = settings["parser_service_url"]
MYSQL_OPTIONS = settings["mysql"]

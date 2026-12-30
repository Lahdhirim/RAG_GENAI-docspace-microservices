from pathlib import Path

from dotenv import load_dotenv
from utils.config import load_config


def initialize_config() -> dict:
    """Initialize and return the selected configuration for the parser service."""
    load_dotenv()
    settings = load_config("parser")
    return settings


# TODO: Replace config settings by Pydantic for better validation
settings = initialize_config()
DATA_DIR = Path(settings.get("data_dir"))
PROVIDER_BASE_URL = settings.get("provider_base_url")
MODEL_NAME = settings.get("model_name")
REDIS_URL = settings.get("redis_url")

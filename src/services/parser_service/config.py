from pathlib import Path

from dotenv import load_dotenv
from utils.config import load_config


def initialize_config() -> dict:
    """Initialize Parser from the selected configuration file."""
    load_dotenv()
    settings = load_config("parser")
    settings["data_dir"] = Path(settings["data_dir"]).resolve()
    return settings


settings = initialize_config()
DATA_DIR = settings["data_dir"]
REDIS_URL = settings["redis_url"]

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

DATA_DIR = Path(os.getenv("DATA_DIR", "data")).resolve()
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

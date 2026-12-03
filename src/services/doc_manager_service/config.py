import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

DATA_DIR = Path(os.getenv("DATA_DIR", "data")).resolve()
PARSER_SERVICE_URL = os.getenv("PARSER_SERVICE_URL", "http://127.0.0.1:8001").rstrip(
    "/"
)

MYSQL_OPTIONS = {
    "host": os.getenv("MYSQL_HOST", "localhost"),
    "port": int(os.getenv("MYSQL_PORT", "3306")),
    "user": os.getenv("MYSQL_USER", "root"),
    "password": os.getenv("MYSQL_PASSWORD", os.getenv("MYSQL_ROOT_PASSWORD")),
    "database": os.getenv("MYSQL_DATABASE"),
    "autocommit": True,
}

mysql_ssl_ca = os.getenv("MYSQL_SSL_CA")
if mysql_ssl_ca:
    MYSQL_OPTIONS.update(
        ssl_ca=mysql_ssl_ca,
        ssl_verify_cert=True,
        ssl_verify_identity=True,
    )

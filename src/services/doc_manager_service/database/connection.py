from mysql.connector.pooling import MySQLConnectionPool
from utils.logger import create_logger

from config import MYSQL_CONFIG

logger = create_logger("database", "logs/database.log")

# Initialize MySQL connection pool
logger.info("[CONNECTION] Connecting to database host: %s", MYSQL_CONFIG["host"])
pool = MySQLConnectionPool(pool_name="docspace", **MYSQL_CONFIG)
logger.info("[CONNECTION] MySQL pool ready with %s connections.", pool.pool_size)

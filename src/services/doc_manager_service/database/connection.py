import mysql.connector
from utils.logger import create_logger

from config import MYSQL_CONFIG

logger = create_logger("database", "logs/database.log")

logger.info("[CONNECTION] Connecting to database host: %s", MYSQL_CONFIG["host"])
connection = mysql.connector.connect(**MYSQL_CONFIG)

if connection.is_connected():
    logger.info("[CONNECTION] Connection to the database was successful.")
    cursor = connection.cursor()
    cursor.execute("SELECT DATABASE()")
    record = cursor.fetchone()
    logger.info("[CONNECTION] You're connected to database: %s", record)
else:
    logger.error("[CONNECTION] Failed to connect to the database.")
    connection.close()

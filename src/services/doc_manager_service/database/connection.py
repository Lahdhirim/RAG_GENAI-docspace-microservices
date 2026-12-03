import mysql.connector
from config import MYSQL_OPTIONS
from utils.logger import create_logger

logger = create_logger("database", "logs/database.log")

host = MYSQL_OPTIONS["host"]
logger.info("[CONNECTION] Connecting to database host: %s", host)
connection = mysql.connector.connect(**MYSQL_OPTIONS)


if connection.is_connected():
    logger.info("[CONNECTION] Connection to the database was successful.")
    cursor = connection.cursor()
    cursor.execute("SELECT DATABASE()")
    record = cursor.fetchone()
    logger.info("[CONNECTION] You're connected to database: %s", record)
else:
    logger.error("[CONNECTION] Failed to connect to the database.")
    connection.close()

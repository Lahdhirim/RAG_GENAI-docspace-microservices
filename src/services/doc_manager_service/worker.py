from apscheduler.executors.pool import ThreadPoolExecutor
from apscheduler.schedulers.blocking import BlockingScheduler
from components.parsing_manager import manage_parsing_jobs
from components.retention import purge_missing_documents
from components.scanner import sync_documents
from database.connection import connection

from config import DATA_DIR

scheduler = BlockingScheduler(executors={"default": ThreadPoolExecutor(max_workers=1)})


def run_cycle():
    """Synchronize documents with the database, then manage parsing jobs."""
    if sync_documents(f"{DATA_DIR}/bronze"):
        purge_missing_documents(connection, DATA_DIR)
    manage_parsing_jobs()


if __name__ == "__main__":
    scheduler.add_job(run_cycle, "interval", seconds=20)
    scheduler.start()

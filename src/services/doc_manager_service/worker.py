from apscheduler.executors.pool import ThreadPoolExecutor
from apscheduler.schedulers.blocking import BlockingScheduler
from components.graph_manager import manage_graph_jobs
from components.parsing_manager import manage_parsing_jobs
from components.scanner import sync_documents

from config import DATA_DIR

scheduler = BlockingScheduler(executors={"default": ThreadPoolExecutor(max_workers=1)})


def run_cycle():
    """Synchronize documents with the database, then manage parsing jobs."""
    sync_documents(f"{DATA_DIR}/bronze")
    manage_parsing_jobs()
    manage_graph_jobs()


scheduler.add_job(run_cycle, "interval", seconds=20)
scheduler.start()

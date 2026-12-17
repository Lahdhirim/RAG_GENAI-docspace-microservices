import asyncio
from time import perf_counter

import cognee
from models.document_status import DocumentStatus
from rq import get_current_job
from utils.logger import create_logger

logger = create_logger("graph_worker", "logs/graph_rag_worker.log")


def ingest_documents(documents: list[dict]):
    """Ingest a batch of documents into Cognee."""

    job = get_current_job()
    start = perf_counter()

    paths = [doc["silver_relative_path"] for doc in documents]
    logger.info(f"[GRAPH INGESTION] Starting ingestion of {len(paths)} documents.")

    try:
        # Update document statuses
        for doc in documents:
            job.meta["documents"][doc["document_id"]] = DocumentStatus.PROCESSING.value
        job.save_meta()

        # Ingest the entire batch
        asyncio.run(
            cognee.remember(
                paths,
                dataset_name="docspace",
                self_improvement=False,
            )
        )

        # Update document statuses
        for doc in documents:
            job.meta["documents"][doc["document_id"]] = DocumentStatus.PROCESSED.value
        job.save_meta()

        logger.info(
            f"[GRAPH INGESTION] Ingestion completed "
            f"in {(perf_counter() - start) / 60:.1f} min."
        )

        return job.meta["documents"]

    except Exception as e:
        for doc in documents:
            job.meta["documents"][doc["document_id"]] = DocumentStatus.FAILED.value
        job.save_meta()
        logger.error(f"[GRAPH INGESTION] Ingestion failed: {e}")
        raise

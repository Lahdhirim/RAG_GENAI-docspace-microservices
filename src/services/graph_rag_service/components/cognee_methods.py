import asyncio
from time import perf_counter

import cognee
from models.document_status import DocumentStatus
from rq import get_current_job
from utils.logger import create_logger

logger = create_logger("graph_worker", "logs/graph_rag_worker.log")


def ingest_documents(documents: dict):
    """Ingest a batch of documents into Cognee."""

    job = get_current_job()
    start = perf_counter()

    # Filter pending documents
    pending_documents = {
        doc_id: doc_props
        for doc_id, doc_props in documents.items()
        if doc_props["status"] == DocumentStatus.PENDING
    }
    paths = [doc["silver_relative_path"] for doc in pending_documents.values()]
    logger.info(f"[GRAPH INGESTION] Starting ingestion of {len(paths)} documents.")

    try:
        # Update document statuses
        for doc_id in pending_documents:
            job.meta["documents"][doc_id]["status"] = DocumentStatus.PROCESSING.value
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
        for doc_id in pending_documents:
            job.meta["documents"][doc_id]["status"] = DocumentStatus.PROCESSED.value
        job.save_meta()

        logger.info(
            f"[GRAPH INGESTION] Ingestion completed "
            f"in {(perf_counter() - start) / 60:.1f} min."
        )

    except Exception as e:
        # Update document statuses
        for doc_id in pending_documents:
            job.meta["documents"][doc_id]["status"] = DocumentStatus.FAILED.value
        job.save_meta()
        logger.error(f"[GRAPH INGESTION] Ingestion failed: {e}")
        raise

import asyncio
from pathlib import Path
from time import perf_counter

import cognee
from models.document_status import DocumentStatus
from rq import get_current_job
from utils.logger import create_logger

logger = create_logger("graph_worker", "logs/graph_rag_worker.log")


async def _delete_from_cognee(documents: list[dict], statuses: dict):
    """Match the original Markdown paths stored by Cognee during ingestion."""
    datasets = await cognee.datasets.list_datasets()
    dataset = next((d for d in datasets if d.name == "docspace"), None)
    if dataset is None:
        for doc in documents:
            statuses[doc["document_id"]] = DocumentStatus.NOT_FOUND.value
        return

    items = await cognee.datasets.list_data(dataset.id)
    data_ids = {item.original_data_location: item.id for item in items}

    for doc in documents:
        document_id = doc["document_id"]
        path = Path(doc["silver_relative_path"]).resolve().as_uri()
        data_id = data_ids.get(path)
        if data_id is None:
            statuses[document_id] = DocumentStatus.NOT_FOUND.value
            continue

        result = await cognee.forget(data_id=data_id, dataset_id=dataset.id)
        if result["status"] == "not_found":
            statuses[document_id] = DocumentStatus.NOT_FOUND.value
        else:
            statuses[document_id] = DocumentStatus.PROCESSED.value


def delete_documents(documents: list[dict]):
    """Delete a batch of documents from Cognee."""
    job = get_current_job()
    start = perf_counter()
    logger.info(f"[GRAPH DELETION] Starting deletion of {len(documents)} documents.")

    try:
        for doc in documents:
            job.meta["documents"][doc["document_id"]] = DocumentStatus.PROCESSING.value
        job.save_meta()

        asyncio.run(_delete_from_cognee(documents, job.meta["documents"]))
        job.save_meta()

        logger.info(
            f"[GRAPH DELETION] Deletion completed "
            f"in {(perf_counter() - start) / 60:.1f} min."
        )

        return job.meta["documents"]

    except Exception as e:
        for doc in documents:
            document_id = doc["document_id"]
            if job.meta["documents"][document_id] == DocumentStatus.PROCESSING.value:
                job.meta["documents"][document_id] = DocumentStatus.FAILED.value
        job.save_meta()
        logger.error(f"[GRAPH DELETION] Deletion failed: {e}")
        raise

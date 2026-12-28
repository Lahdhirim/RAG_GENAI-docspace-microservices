from enum import Enum


class JobStatus(str, Enum):
    """Parsing job statuses."""

    QUEUED = "QUEUED"
    NOT_FOUND = "NOT_FOUND"
    RUNNING = "RUNNING"
    FAILED = "FAILED"
    COMPLETED = "COMPLETED"
    NOT_STARTED = "NOT_STARTED"
    UNKNOWN = "UNKNOWN"


status_mapping = {
    "queued": JobStatus.QUEUED,
    "deferred": JobStatus.QUEUED,
    "scheduled": JobStatus.QUEUED,
    "started": JobStatus.RUNNING,
    "finished": JobStatus.COMPLETED,
    "failed": JobStatus.FAILED,
    "stopped": JobStatus.FAILED,
    "canceled": JobStatus.FAILED,
}

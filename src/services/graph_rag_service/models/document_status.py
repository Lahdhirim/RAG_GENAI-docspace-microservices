from enum import Enum


class DocumentStatus(Enum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    PROCESSED = "PROCESSED"
    FAILED = "FAILED"
    NOT_FOUND = "NOT_FOUND"

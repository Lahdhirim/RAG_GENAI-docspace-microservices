import logging

from database.connection import pool

logger = logging.getLogger("database")
connection = pool.get_connection()
cursor = connection.cursor()

# Create the documents table
documents_creation_query = """
CREATE TABLE IF NOT EXISTS documents (
    id CHAR(64) PRIMARY KEY,
    relative_path VARCHAR(1024) NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    extension VARCHAR(10) NOT NULL,
    content_hash CHAR(64) NOT NULL,

    size_bytes BIGINT UNSIGNED NOT NULL,
    file_created_at DATETIME NULL,
    file_modified_at DATETIME NULL,
    file_accessed_at DATETIME NULL,

    is_present BOOLEAN NOT NULL DEFAULT TRUE,
    parsing_submission_status ENUM('NOT_SUBMITTED', 'SUBMITTED', 'FAILED')
        NOT NULL DEFAULT 'NOT_SUBMITTED',
    parsing_submission_error TEXT NULL,
    is_parsed BOOLEAN NOT NULL DEFAULT FALSE,

    graph_submission_status ENUM('NOT_SUBMITTED', 'SUBMITTED', 'FAILED')
        NOT NULL DEFAULT 'NOT_SUBMITTED',
    graph_submission_error TEXT NULL,
    is_ingested BOOLEAN NOT NULL DEFAULT FALSE,

    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,
    
    INDEX idx_documents_to_parse (parsing_submission_status, is_parsed, is_present),
    INDEX idx_documents_to_ingest (graph_submission_status, is_ingested, is_parsed, is_present)
);
"""
try:
    cursor.execute(documents_creation_query)
    logger.info("[TABLES DOCUMENTS] Table created successfully.")
except Exception as e:
    logger.error("[TABLES DOCUMENTS] Error creating table: %s", e)
    raise e

# Create the parsing jobs table
jobs_creation_query = """
CREATE TABLE IF NOT EXISTS parsing_jobs (
    job_id VARCHAR(64) PRIMARY KEY,
    document_id CHAR(64) NOT NULL,
    relative_path VARCHAR(1024) NOT NULL,

    submitted_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status ENUM('QUEUED', 'NOT_FOUND', 'RUNNING', 'COMPLETED', 'FAILED', 'NOT_STARTED', 'UNKNOWN')
        NOT NULL DEFAULT 'NOT_STARTED',

    started_at DATETIME NULL,
    finished_at DATETIME NULL,

    waiting_duration FLOAT NULL,
    execution_duration FLOAT NULL,

    content LONGTEXT NULL,
    silver_relative_path VARCHAR(1024) NULL,
    error TEXT NULL,

    INDEX idx_jobs_status (status),
    INDEX idx_jobs_document_status (document_id, status),
    FOREIGN KEY (document_id) REFERENCES documents(id)
);
"""

try:
    cursor.execute(jobs_creation_query)
    logger.info("[TABLES PARSING JOBS] Table created successfully.")
except Exception as e:
    logger.error("[TABLES PARSING JOBS] Error creating table: %s", e)
    raise e

# Create the graph jobs table
jobs_creation_query = """
CREATE TABLE IF NOT EXISTS graph_jobs (
    job_id VARCHAR(64) NOT NULL,
    document_id CHAR(64) NOT NULL,
    document_status ENUM('PENDING', 'PROCESSING', 'PROCESSED', 'FAILED', 'NOT_FOUND', 'NOT_STARTED')
        NOT NULL DEFAULT 'NOT_STARTED',

    submitted_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    job_status ENUM('QUEUED', 'NOT_FOUND', 'RUNNING', 'COMPLETED', 'FAILED', 'NOT_STARTED', 'UNKNOWN')
        NOT NULL DEFAULT 'NOT_STARTED',

    started_at DATETIME NULL,
    finished_at DATETIME NULL,

    waiting_duration FLOAT NULL,
    execution_duration FLOAT NULL,

    error TEXT NULL,

    PRIMARY KEY (job_id, document_id),

    INDEX idx_jobs_status (job_status),
    INDEX idx_jobs_document_status (document_id, job_status),
    FOREIGN KEY (document_id) REFERENCES documents(id)
);
"""

try:
    cursor.execute(jobs_creation_query)
    logger.info("[TABLES GRAPH JOBS] Table created successfully.")
except Exception as e:
    logger.error("[TABLES GRAPH JOBS] Error creating table: %s", e)
    raise e


# Close the cursor and return the connection to the pool
cursor.close()
connection.close()

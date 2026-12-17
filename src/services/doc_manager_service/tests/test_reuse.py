"""Content reuse against real document and job tables."""

from pathlib import Path
from unittest.mock import patch

from components.reuse import documents_to_submit
from models.document import Document

from tests.mysql_case import MySQLCase


class ReuseTests(MySQLCase):
    def setUp(self):
        super().setUp()
        self.source = self.document("source")
        self.copy = self.document("copy")

    def document(self, name, content_hash="a" * 64):
        doc = Document(
            id=name,
            relative_path=f"reports/{name}.pdf",
            filename=name,
            extension=".pdf",
            size_bytes=20,
            content_hash=content_hash,
        )
        self.cursor.execute(
            """
            INSERT INTO documents (id, relative_path, file_name, extension, size_bytes, content_hash)
            VALUES (%s, %s, %s, '.pdf', 20, %s)
            """,
            (doc.id, doc.relative_path, name, content_hash),
        )
        return doc

    def add_job(self, status="COMPLETED", content="# Résumé"):
        self.cursor.execute("UPDATE documents SET is_parsed=TRUE WHERE id='source'")
        self.cursor.execute(
            """
            INSERT INTO jobs (job_id, document_id, relative_path, status, content, silver_relative_path)
            VALUES ('original', 'source', 'source.pdf', %s, %s, 'source.md')
            """,
            (status, content),
        )

    def submissions(self, *documents):
        return documents_to_submit(list(documents), self.root, self.connection)

    def test_completed_copy_has_its_own_job_and_preview(self):
        self.add_job()
        other = self.document("other", "b" * 64)
        self.assertEqual(self.submissions(self.copy, other), [other])
        self.assertEqual(self.submissions(self.copy), [])
        output = self.root / "silver/reports/copy.md"
        self.assertEqual(output.read_text(encoding="utf-8"), "# Résumé")
        self.cursor.execute("""
            SELECT d.is_parsed, d.submission_status, j.status, j.content, j.silver_relative_path
            FROM documents d JOIN jobs j ON d.id = j.document_id WHERE d.id='copy'
            """)
        self.assertEqual(
            self.cursor.fetchall(),
            [(1, "SUBMITTED", "COMPLETED", "# Résumé", str(output))],
        )

    def test_first_copy_submits_once_and_the_next_waits_only_for_active_jobs(self):
        self.assertEqual(self.submissions(self.source, self.copy), [self.source])
        self.add_job("QUEUED", None)
        for status in ("QUEUED", "RUNNING", "FAILED", "UNKNOWN", "NOT_FOUND"):
            with self.subTest(status=status):
                self.cursor.execute("UPDATE jobs SET status=%s", (status,))
                expected = [] if status in ("QUEUED", "RUNNING") else [self.copy]
                self.assertEqual(self.submissions(self.copy), expected)

    def test_no_reuse_without_successful_content(self):
        self.add_job("FAILED")
        self.assertEqual(self.submissions(self.copy), [self.copy])
        for content in (None, "", " \n\t"):
            self.cursor.execute(
                "UPDATE jobs SET status='COMPLETED', content=%s", (content,)
            )
            self.assertEqual(self.submissions(self.copy), [self.copy])

    def test_completed_markdown_is_enough_without_a_source_preview(self):
        self.add_job()
        self.cursor.execute("UPDATE jobs SET silver_relative_path=NULL")
        self.cursor.execute("UPDATE documents SET is_parsed=FALSE WHERE id='source'")
        self.assertEqual(self.submissions(self.copy), [])
        output = self.root / "silver/reports/copy.md"
        self.assertEqual(output.read_text(encoding="utf-8"), "# Résumé")

    def test_multiple_copies_can_reuse_a_moved_source(self):
        self.add_job()
        self.cursor.execute("UPDATE documents SET is_present=FALSE WHERE id='source'")
        second = self.document("second")
        self.assertEqual(self.submissions(self.copy, second), [])
        for name in ("copy", "second"):
            output = self.root / f"silver/reports/{name}.md"
            self.assertEqual(output.read_text(encoding="utf-8"), "# Résumé")

    def test_symlink_cannot_redirect_markdown_outside_silver(self):
        self.add_job()
        (self.root / "silver").mkdir()
        (self.root / "silver/reports").symlink_to(self.root, target_is_directory=True)
        with self.assertLogs("components.reuse", "ERROR"):
            self.assertEqual(self.submissions(self.copy), [])
        self.assertFalse((self.root / "copy.md").exists())

    def test_write_failure_rolls_back_both_rows_and_retries(self):
        self.add_job()
        with (
            patch.object(Path, "replace", side_effect=OSError("read-only")),
            self.assertLogs("components.reuse", "ERROR"),
        ):
            self.assertEqual(self.submissions(self.copy), [])
        self.assertEqual(list((self.root / "silver/reports").iterdir()), [])
        self.cursor.execute(
            "SELECT is_parsed, submission_status FROM documents WHERE id='copy'"
        )
        self.assertEqual(self.cursor.fetchall(), [(0, "NOT_SUBMITTED")])
        self.cursor.execute("SELECT job_id FROM jobs WHERE document_id='copy'")
        self.assertEqual(self.cursor.fetchall(), [])
        self.assertEqual(self.submissions(self.copy), [])
        self.assertTrue((self.root / "silver/reports/copy.md").is_file())

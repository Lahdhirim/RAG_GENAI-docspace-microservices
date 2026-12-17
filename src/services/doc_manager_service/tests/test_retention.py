"""Missing-file lifetime, SQL rollback and safe Markdown cleanup."""

import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import mysql.connector
from components.retention import purge_missing_documents

from tests.mysql_case import MySQLCase


class RetentionTests(MySQLCase):
    def setUp(self):
        super().setUp()
        self.cursor.execute("DELETE FROM deleted_documents")
        # Freeze the session clock to test exactly seven days.
        self.cursor.execute("SET timestamp = 1800000000")
        self.output = self.root / "silver/reports/report.md"
        self.output.parent.mkdir(parents=True)
        self.cursor.execute("""
            INSERT INTO documents (id,relative_path,file_name,extension,content_hash,size_bytes)
            VALUES ('doc','reports/report.pdf','report','.pdf','hash',12)
        """)

    def rows(self, sql):
        self.cursor.execute(sql)
        return self.cursor.fetchall()

    def expire(self):
        self.cursor.execute("""
            UPDATE documents SET is_present=FALSE,
            missing_since=NOW() - INTERVAL 8 DAY WHERE id='doc'
        """)

    def add_result(self):
        self.output.write_text("# Résumé", encoding="utf-8")
        self.cursor.execute(
            """
            INSERT INTO jobs (job_id, document_id, relative_path, status, content, silver_relative_path)
            VALUES ('done', 'doc', 'reports/report.pdf', 'COMPLETED', '# Résumé', %s),
                   ('failed', 'doc', 'reports/report.pdf', 'FAILED', 'partial', NULL)
            """,
            (str(self.output),),
        )

    def purge(self):
        purge_missing_documents(self.connection, self.root)

    def test_strict_cutoff_and_restoration_reset_the_clock(self):
        module = SimpleNamespace(connection=self.connection)
        with patch.dict(sys.modules, {"database.connection": module}):
            import database.queries as queries

            self.addCleanup(queries.cursor.close)

        queries.mark_document_as_deleted_query("doc")
        self.cursor.execute("SET timestamp = 1800604800")
        self.purge()
        self.assertEqual(self.rows("SELECT id FROM documents"), [("doc",)])
        queries.mark_document_as_present_query("doc")
        self.assertEqual(self.rows("SELECT missing_since FROM documents"), [(None,)])
        queries.mark_document_as_deleted_query("doc")
        self.cursor.execute("SET timestamp = 1800604801")
        self.purge()
        self.assertFalse(self.rows("SELECT * FROM deleted_documents"))
        self.cursor.execute("SET timestamp = 1801209601")
        self.purge()
        self.assertEqual(self.rows("SELECT content FROM deleted_documents"), [(None,)])

    def test_archive_keeps_success_only_and_removes_all_live_results(self):
        self.add_result()
        self.expire()
        self.purge()
        self.purge()
        self.assertFalse(self.output.exists())
        self.assertFalse(self.rows("SELECT * FROM documents"))
        self.assertFalse(self.rows("SELECT * FROM jobs"))
        self.assertEqual(
            self.rows(
                "SELECT document_id,relative_path,content,deleted_at=NOW() FROM deleted_documents"
            ),
            [("doc", "reports/report.pdf", "# Résumé", 1)],
        )

    def test_new_document_at_same_path_keeps_its_output(self):
        self.add_result()
        self.expire()
        self.cursor.execute("""
            INSERT INTO documents (id,relative_path,file_name,extension,content_hash,size_bytes)
            VALUES ('new','reports/report.pdf','report','.pdf','different',99)
        """)
        self.output.write_text("replacement", encoding="utf-8")
        self.purge()
        self.assertEqual(self.output.read_text(encoding="utf-8"), "replacement")
        self.assertEqual(self.rows("SELECT id FROM documents"), [("new",)])
        # Even if the replacement never finishes parsing, cleanup can resume later.
        self.cursor.execute(
            "UPDATE documents SET is_present=FALSE, missing_since=NOW() - INTERVAL 8 DAY"
        )
        self.purge()
        self.assertFalse(self.output.exists())

    def test_cleanup_never_follows_a_symlink(self):
        self.add_result()
        self.expire()
        outside = self.root / "unrelated.md"
        self.output.rename(outside)
        self.output.symlink_to(outside)
        with self.assertLogs("database", "WARNING"):
            self.purge()
        self.assertEqual(outside.read_text(encoding="utf-8"), "# Résumé")

    def test_same_id_can_be_archived_again_after_a_later_import(self):
        self.expire()
        self.purge()
        self.cursor.execute("""
            INSERT INTO documents (id,relative_path,file_name,extension,content_hash,size_bytes)
            VALUES ('doc','reports/report.pdf','report','.pdf','hash',12)
        """)
        self.add_result()
        self.expire()
        self.purge()
        self.assertEqual(
            self.rows("SELECT content FROM deleted_documents ORDER BY archive_id"),
            [(None,), ("# Résumé",)],
        )

    def test_failed_delete_rolls_back_jobs_and_archive_before_touching_disk(self):
        self.expire()
        self.add_result()
        self.cursor.execute("""
            CREATE TRIGGER reject_delete BEFORE DELETE ON documents FOR EACH ROW
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='simulated error'
        """)
        self.addCleanup(self.cursor.execute, "DROP TRIGGER reject_delete")
        with self.assertRaises(mysql.connector.Error):
            self.purge()
        self.assertEqual(self.rows("SELECT COUNT(*) FROM jobs"), [(2,)])
        self.assertTrue(self.rows("SELECT * FROM documents"))
        self.assertFalse(self.rows("SELECT * FROM deleted_documents"))
        self.assertTrue(self.output.exists())

    def test_file_cleanup_retries_without_archiving_twice(self):
        self.expire()
        self.add_result()
        with (
            patch.object(Path, "unlink", side_effect=OSError("read-only")),
            self.assertLogs("database", "ERROR"),
        ):
            self.purge()
        self.assertEqual(
            self.rows("SELECT cleanup_pending FROM deleted_documents"), [(1,)]
        )
        self.purge()
        self.assertEqual(
            self.rows("SELECT cleanup_pending FROM deleted_documents"), [(0,)]
        )
        self.assertFalse(self.output.exists())

    def test_retention_uses_only_the_recorded_absence(self):
        self.cursor.execute("""
            UPDATE documents SET is_present=FALSE, missing_since=NOW(),
                updated_at=NOW() - INTERVAL 30 DAY
        """)
        self.install_schema()
        self.purge()
        self.assertEqual(self.rows("SELECT missing_since=NOW() FROM documents"), [(1,)])
        self.cursor.execute("""
            UPDATE documents SET missing_since=NOW() - INTERVAL 8 DAY, updated_at=NOW()
        """)
        self.purge()
        self.assertEqual(
            self.rows("SELECT document_id FROM deleted_documents"), [("doc",)]
        )

"""From doc_manager_service run python -m unittest discover -s tests -v
with DOCSPACE_TEST_MYSQL_SOCKET set to an isolated local MySQL test socket.
"""

import os
import runpy
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

import mysql.connector

SOCKET = os.getenv("DOCSPACE_TEST_MYSQL_SOCKET")


@unittest.skipUnless(SOCKET, "Set DOCSPACE_TEST_MYSQL_SOCKET to run MySQL tests")
class MySQLCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.database = "test_doc_manager_" + uuid4().hex
        cls.options = dict(user="root", unix_socket=SOCKET, autocommit=True)
        cls.connection = mysql.connector.connect(**cls.options)
        cls.addClassCleanup(cls.connection.close)
        cls.cursor = cls.connection.cursor()
        cls.addClassCleanup(cls.cursor.close)
        cls.cursor.execute(f"CREATE DATABASE {cls.database}")
        cls.addClassCleanup(cls.cursor.execute, f"DROP DATABASE {cls.database}")
        cls.connection.database = cls.database
        cls.install_schema()

    @classmethod
    def install_schema(cls):
        # Use the actual initializer without touching the service's configured database.
        with mysql.connector.connect(**cls.options, database=cls.database) as setup:
            module = SimpleNamespace(connection=setup, cursor=setup.cursor())
            with patch.dict(sys.modules, {"database.connection": module}):
                runpy.run_module("database.tables")

    def setUp(self):
        self.cursor.execute("DELETE FROM jobs")
        self.cursor.execute("DELETE FROM documents")
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

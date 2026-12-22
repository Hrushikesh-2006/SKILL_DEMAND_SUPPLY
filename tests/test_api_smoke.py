import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from app import main


class ApiSmokeTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.addCleanup(main.load.cache_clear)
        main.load.cache_clear()
        self.patch = patch.object(main, "DATA", Path(self.folder.name))
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.client = TestClient(main.app)

    def test_health(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")

    def test_overview_without_data(self):
        response = self.client.get("/api/overview")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("advertised_postings", response.json()["metrics"])

    def test_readiness_without_data(self):
        response = self.client.get("/api/evidence/readiness")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["capabilities"]["district_skill_gap"]["status"], "needs_data")

    def test_explorer_options(self):
        response = self.client.get("/api/explorer/options")
        self.assertEqual(response.status_code, 200)
        self.assertIn("roles", response.json())

    def test_unknown_export(self):
        self.assertEqual(self.client.get("/api/powerbi/exports/unknown").status_code, 404)

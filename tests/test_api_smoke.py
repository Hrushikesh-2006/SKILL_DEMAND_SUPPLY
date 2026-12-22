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

    def test_missing_salary_and_duplicate_internships(self):
        (main.DATA/'job_postings.csv').write_text('role,salary_monthly_inr\nExample,\n')
        self.assertIsNone(self.client.get('/api/overview').json()['metrics']['median_posted_salary_inr_month'])
        (main.DATA/'internships.csv').write_text(
            'internship_id,role,skills,applications,stipend_min_inr,stipend_max_inr\n'
            '1,Sales,Excel,4,,\n1,Sales,Excel,5,,\n2,Sales,Excel,7,,\n')
        summary=self.client.get('/api/internships').json()
        self.assertEqual((summary['raw_rows'],summary['records'],summary['applications_total']),(3,2,7))
        self.assertEqual(self.client.get('/api/internship-search').json()['total'],2)

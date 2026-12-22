"""Unit tests for evidence inventory; run with python -m unittest discover -s tests."""
import tempfile
import unittest
from pathlib import Path

from app.evidence_readiness import evidence_readiness


class EvidenceReadinessTests(unittest.TestCase):
    def test_missing_inputs_are_not_claimed_available(self):
        with tempfile.TemporaryDirectory() as directory:
            result = evidence_readiness(Path(directory))
            self.assertEqual(result["capabilities"]["district_skill_gap"]["status"], "needs_data")
            self.assertEqual(result["capabilities"]["demand_forecasting"]["status"], "needs_data")

    def test_headers_only_do_not_count_as_dataset(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            (folder / "job_postings.csv").write_text("role,location\n", encoding="utf-8")
            self.assertFalse(evidence_readiness(folder)["inputs"]["job_postings"]["present_nonempty"])

    def test_present_data_still_requires_validation(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            (folder / "job_postings.csv").write_text("role,location\nAnalyst,Hyderabad\n", encoding="utf-8")
            result = evidence_readiness(folder)
            self.assertEqual(result["capabilities"]["role_explorer"]["status"], "inputs_present_unvalidated")
            self.assertEqual(result["capabilities"]["district_skill_gap"]["status"], "needs_data")


if __name__ == "__main__":
    unittest.main()

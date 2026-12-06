import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check_research_portal import ROOT, validate
from generate_research_routes import generate, planned_routes

class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "_data/research_portal.json").read_text(encoding="utf-8"))

    def test_all_committed_routes_are_current(self):
        self.assertEqual(generate(self.data, check=True), len(planned_routes(self.data)))

    def test_generate_in_empty_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertEqual(generate(self.data, root), len(planned_routes(self.data)))
            self.assertEqual(generate(self.data, root, check=True), len(planned_routes(self.data)))

    def test_duplicate_slug(self):
        self.data["records"].append(copy.deepcopy(self.data["records"][0]))
        with self.assertRaises(ValueError):
            validate(self.data)

    def test_bad_date(self):
        self.data["records"][0]["date"] = "2026-02-30"
        with self.assertRaises(ValueError):
            validate(self.data)

    def test_unknown_project(self):
        self.data["records"][2]["projects"] = ["unrecorded-project"]
        with self.assertRaises(ValueError):
            validate(self.data)

    def test_private_record(self):
        self.data["records"][0]["visibility"] = "draft"
        with self.assertRaises(ValueError):
            planned_routes(self.data)

    def test_unsafe_route(self):
        self.data["records"][0]["url"] = "/research/../../"
        with self.assertRaises(ValueError):
            planned_routes(self.data)

    def test_unsubstantiated_verified_result(self):
        item = self.data["records"][0]
        item["status"] = "Published"
        with self.assertRaises(ValueError):
            validate(self.data)

    def test_completed_phase_requires_evidence(self):
        self.data["records"][0]["phases"][0]["status"] = "Completed"
        with self.assertRaises(ValueError):
            validate(self.data)

    def test_unknown_related_record(self):
        self.data["records"][0]["related"] = ["missing"]
        with self.assertRaises(ValueError):
            validate(self.data)

    def test_unsafe_phase_url(self):
        self.data["records"][0]["phases"][0]["evidence_url"] = "javascript:alert(1)"
        with self.assertRaises(ValueError):
            validate(self.data)

    def test_refuses_to_overwrite_authored_page(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "research/mathematics/index.html"
            target.parent.mkdir(parents=True)
            target.write_text("authored content", encoding="utf-8")
            with self.assertRaises(ValueError):
                generate(self.data, root)
            self.assertEqual(target.read_text(encoding="utf-8"), "authored content")

if __name__ == "__main__":
    unittest.main()

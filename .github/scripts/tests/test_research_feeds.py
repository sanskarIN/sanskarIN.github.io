import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from research_feeds import ROOT, generate, render

class FeedTests(unittest.TestCase):
    def setUp(self):
        self.catalog = json.loads((ROOT / "_data/research_portal.json").read_text(encoding="utf-8"))
        self.base_feeds = 3 + len(self.catalog["categories"]) + sum(
            item["kind"] == "project" and item["visibility"] == "public"
            for item in self.catalog["records"]
        )

    def test_committed_feeds(self):
        self.assertEqual(generate(self.catalog, check=True), self.base_feeds)
        feed = ROOT / "research/projects/axiom-mind/feed.xml"
        self.assertIn('feed_key: "axiom-mind"', feed.read_text(encoding="utf-8"))

    def test_new_public_project_gets_feed(self):
        project = copy.deepcopy(self.catalog["records"][0])
        project.update(id="new-project", url="/research/projects/new-project/", title="New project")
        self.catalog["records"].append(project)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertEqual(generate(self.catalog, root), self.base_feeds + 1)
            self.assertTrue((root / "research/projects/new-project/feed.xml").is_file())
            self.assertEqual(generate(self.catalog, root, check=True), self.base_feeds + 1)

    def test_private_project_excluded(self):
        private = next(item for item in self.catalog["records"] if item["kind"] == "project")
        private["visibility"] = "draft"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertEqual(generate(self.catalog, root), self.base_feeds - 1)
            self.assertFalse((root / private["url"].lstrip("/") / "feed.xml").exists())

    def test_path_traversal_rejected(self):
        with self.assertRaises(ValueError):
            render("/research/../", "Bad", "all", "")

    def test_authored_feed_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "research/feed.xml"
            path.parent.mkdir()
            path.write_text("authored")
            with self.assertRaises(ValueError):
                generate(self.catalog, root)
            self.assertEqual(path.read_text(), "authored")

if __name__ == "__main__":
    unittest.main()

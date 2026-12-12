from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from urllib.parse import urljoin

from webserver import create_app


class CatalogueHostnameTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "differently named project"
        part = self.root / "parts" / "wheel_608"
        part.mkdir(parents=True)
        (part / "working.yaml").write_text("name: Wheel 608\ntaxonomy_1: bearings\nmd5_6: a12345\n")
        (part / "drawing.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"/>')
        (part / "label.pdf").write_bytes(b"%PDF-1.4\n")
        self.client = create_app({"REPO_ROOT": self.root, "TESTING": True}).test_client()

    def test_root_navigation_uses_the_requested_hostname(self):
        for origin in ("http://oomp.bv", "http://catalogue.test:5703", "http://127.0.0.1"):
            with self.subTest(origin=origin):
                response = self.client.get("/", base_url=origin)
                self.assertEqual(urljoin(origin, response.location), origin + "/explore")
                page = self.client.get("/explore?q=608", base_url=origin)
                self.assertEqual(page.status_code, 200)
                html = page.get_data(as_text=True)
                for path in ("/static/style.css", "/short_names", "/add", "/parts/wheel_608"):
                    self.assertIn('href="' + path + '"', html)
                self.assertIn('action="/reload/fast"', html)
                viewer = self.client.get("/parts/wheel_608/viewer-data", base_url=origin).get_json()
                self.assertEqual(viewer["items"][0]["originalUrl"], "/parts/wheel_608/drawing.svg")
                self.assertEqual(self.client.get("/parts/wheel_608", base_url=origin).status_code, 200)
                shortlink = self.client.get("/id/a12345", base_url=origin)
                self.assertEqual(shortlink.location, "/parts/wheel_608")

    def test_reload_returns_to_current_alias(self):
        origin = "http://oomp.bv"
        target = origin + "/explore?q=608"
        for referrer, expected in ((target, target), ("http://catalogue.test/explore", origin + "/explore")):
            with self.subTest(referrer=referrer):
                response = self.client.post("/reload/fast", base_url=origin, headers={"Referer": referrer})
                self.assertEqual(urljoin(origin, response.location), expected)

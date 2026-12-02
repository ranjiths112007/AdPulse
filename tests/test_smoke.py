import unittest
from fastapi.testclient import TestClient

from api.index import app


class AdPulseSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(app)

    def test_health_and_root(self) -> None:
        health = self.client.get("/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json().get("app"), "AdPulse")

        root = self.client.get("/")
        self.assertEqual(root.status_code, 200)
        self.assertIn("AdPulse", root.text)

    def test_status_and_sample_cache(self) -> None:
        status = self.client.get("/api/status")
        self.assertEqual(status.status_code, 200)
        body = status.json()
        self.assertTrue(body["ready"])
        self.assertGreaterEqual(body["cached_breakdowns"], 4)
        self.assertIn("gemini_key_set", body)

        sample = self.client.get("/api/sample")
        self.assertEqual(sample.status_code, 200)
        payload = sample.json()
        self.assertIn("breakdowns", payload)
        self.assertIn("report", payload)
        self.assertGreaterEqual(len(payload["breakdowns"]), 4)

    def test_upload_validation_rejects_single_file(self) -> None:
        res = self.client.post(
            "/api/audit-uploads",
            files=[("files", ("one.png", b"fake-png-bytes", "image/png"))],
        )
        self.assertEqual(res.status_code, 400)


if __name__ == "__main__":
    unittest.main()

import unittest
from io import BytesIO
from unittest.mock import patch
from PIL import Image
from fastapi.testclient import TestClient

from api.index import app
from engine import auditor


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

    def test_duplicate_upload_filenames_get_unique_ad_ids(self) -> None:
        buf = BytesIO()
        Image.new("RGB", (32, 32), color="red").save(buf, format="JPEG")
        jpeg_bytes = buf.getvalue()

        with (
            patch.object(auditor, "_create_gemini_client", return_value=object()),
            patch.object(auditor, "_extract_creative_signals", side_effect=lambda *_a, **_kw: {"hook": "H", "cta": "C"}),
            patch.object(
                auditor,
                "_score_portfolio",
                side_effect=lambda _c, sigs: {
                    "scored_ads": [{"ad_id": s["ad_id"], "score": 8.0} for s in sigs],
                    "top_performers": [sigs[0]["ad_id"]],
                    "bottom_performers": [],
                    "pattern_analysis": "ok",
                    "creative_ideas": [],
                },
            ),
        ):
            out = auditor.audit_uploaded_creatives([
                ("images.jpg", jpeg_bytes),
                ("images.jpg", jpeg_bytes),
            ])

        ids = [b["ad_id"] for b in out["breakdowns"]]
        self.assertEqual(ids, ["ad_1", "ad_2"])
        self.assertEqual([s["ad_id"] for s in out["report"]["scored_ads"]], ["ad_1", "ad_2"])


if __name__ == "__main__":
    unittest.main()

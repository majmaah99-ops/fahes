"""Research endpoint tests; never send a file to a live third party in CI."""
from __future__ import annotations

import io
import json
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from app import app
from retina_research import (
    MODEL_SOURCE,
    PROVIDER_URL,
    ResearchInferenceError,
    run_research_grader,
)


def fake_fundus_photo() -> bytes:
    image = Image.new("RGB", (400, 400), (80, 80, 80))
    draw = ImageDraw.Draw(image)
    for x in range(0, 400, 12):
        for y in range(0, 400, 12):
            if (x // 12 + y // 12) % 2:
                draw.rectangle((x, y, x + 11, y + 11), fill=(175, 175, 175))
    stream = io.BytesIO()
    image.save(stream, format="PNG")
    return stream.getvalue()


class ResearchOnlyFundusTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.image = fake_fundus_photo()

    def _post(self, **fields):
        data = {
            "image_type": "fundus",
            "synthetic_test_only": "true",
            "external_transfer_consent": "true",
        }
        data.update(fields)
        return self.client.post(
            "/api/research/fundus",
            data=data,
            files={"file": ("synthetic.png", self.image, "image/png")},
        )

    def test_model_info_discloses_research_only_scope(self):
        response = self.client.get("/api/research/model-info")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["not_approved_for_clinical_screening"])
        self.assertFalse(data["remote_service_health_checked"])
        self.assertEqual(data["source"], MODEL_SOURCE)

    @patch("app.run_research_grader")
    def test_rejects_external_eye_image_even_if_consented(self, upstream):
        response = self._post(image_type="external")
        self.assertEqual(response.status_code, 422)
        upstream.assert_not_called()

    @patch("app.run_research_grader")
    def test_rejects_without_synthetic_acknowledgment(self, upstream):
        response = self._post(synthetic_test_only="false")
        self.assertEqual(response.status_code, 403)
        upstream.assert_not_called()

    @patch("app.run_research_grader")
    def test_rejects_without_external_transfer_consent(self, upstream):
        response = self._post(external_transfer_consent="false")
        self.assertEqual(response.status_code, 403)
        upstream.assert_not_called()

    @patch("app.run_research_grader")
    def test_real_model_adapter_invoked_only_when_both_acknowledged(self, upstream):
        upstream.return_value = {
            "mode": "synthetic_images_research_only",
            "research_grade": 2,
            "research_grade_label": "درجة 2 بحسب النموذج البحثي",
            "research_referable_flag": True,
            "experimental_only": True,
            "clinical_diagnosis": None,
            "patient_referral_decision": None,
            "diabetes_diagnosis": None,
        }
        response = self._post()
        self.assertEqual(response.status_code, 200, response.text)
        data = response.json()
        self.assertEqual(data["research_model"]["research_grade"], 2)
        self.assertIsNone(data["research_model"]["diabetes_diagnosis"])
        self.assertTrue(data["independent_symptom_triage"])
        self.assertFalse(data["technical_image_quality"]["anatomy_verified"])
        self.assertEqual(upstream.call_count, 1)
        request_args, _ = upstream.call_args
        self.assertEqual(request_args[0], self.image)
        self.assertEqual(request_args[1], "image/png")

    @patch("app.run_research_grader")
    def test_downstream_failure_fails_closed_no_fake_grade(self, upstream):
        upstream.side_effect = ResearchInferenceError("النموذج البحثي غير متاح")
        response = self._post()
        self.assertEqual(response.status_code, 503)
        self.assertNotIn("research_grade", response.text)

    def test_malformed_or_untrusted_provider_result_rejected(self):
        class FakeResponse:
            status = 200
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def geturl(self): return PROVIDER_URL
            def read(self, length): return b'{"grade":2,"referable":false}'
        class FakeOpener:
            def open(self, req, timeout): return FakeResponse()
        with patch("retina_research.urllib.request.build_opener", return_value=FakeOpener()):
            with self.assertRaises(ResearchInferenceError):
                run_research_grader(self.image, "image/png")

    def test_provider_cannot_redirect_the_test_image(self):
        class FakeResponse:
            status = 200
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def geturl(self): return "https://malicious.example/upload"
            def read(self, length): return b'{"grade":1,"referable":false}'
        class FakeOpener:
            def open(self, req, timeout): return FakeResponse()
        with patch("retina_research.urllib.request.build_opener", return_value=FakeOpener()):
            with self.assertRaises(ResearchInferenceError):
                run_research_grader(self.image, "image/png")

    def test_frontend_discloses_external_transfer_and_test_only(self):
        markup = self.client.get("/").text
        self.assertIn('id="research-synthetic"', markup)
        self.assertIn('id="research-transfer"', markup)
        self.assertIn('"/api/research/fundus"', markup)
        self.assertIn("تصنيف الصورة البحثي — غير معتمد طبيًا", markup)
        self.assertIn("الصور إلى المزود البحثي", markup)


if __name__ == "__main__":
    unittest.main()

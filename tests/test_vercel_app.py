"""End-to-end route smoke checks for the Vercel FastAPI entrypoint."""
import io
import json
import unittest

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from app import app

client = TestClient(app)


class VercelFastAPITests(unittest.TestCase):
    def test_homepage_renders_arabic_working_frontend(self):
        response = client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("فاحص", response.text)
        self.assertIn('fetch("/api/screen"', response.text)
        self.assertIn('id="camera-start"', response.text)

    def test_health_endpoint_reports_not_diagnostic(self):
        response = client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertIs(response.json()["diagnostic_model"], False)

    def test_no_image_urgent_symptom_still_alerts(self):
        response = client.post(
            "/api/screen",
            data={
                "symptoms": json.dumps(["sudden_loss"]),
                "image_type": "external",
                "has_diabetes": "false",
                "age": "42",
            },
        )
        self.assertEqual(response.status_code, 200, response.text)
        data = response.json()
        self.assertEqual(data["triage"]["priority"], "urgent")
        self.assertIsNone(data["quality"])
        self.assertIsNone(data["triage"]["disease_probability"])
        obs = next(
            entry["resource"] for entry in data["fhir"]["entry"]
            if entry["resource"]["resourceType"] == "Observation"
        )
        self.assertIn("dataAbsentReason", obs)
        self.assertNotIn("valueBoolean", obs)

    def test_valid_uploaded_image_reports_only_technical_quality(self):
        photo = Image.new("RGB", (400, 400), (125, 125, 125))
        buf = io.BytesIO()
        photo.save(buf, format="PNG")
        response = client.post(
            "/api/screen",
            data={"image_type": "external", "symptoms": "[]", "age": ""},
            files={"file": ("eye.png", buf.getvalue(), "image/png")},
        )
        self.assertEqual(response.status_code, 200, response.text)
        data = response.json()
        self.assertIsNotNone(data["quality"])
        self.assertFalse(data["quality"]["anatomy_verified"])
        self.assertIsNone(data["triage"]["medical_diagnosis"])

    def test_different_photos_same_symptoms_same_triage_but_different_quality(self):
        """Technical image differences must never masquerade as disease detection."""
        flat = Image.new("RGB", (400, 400), (125, 125, 125))
        patterned = Image.new("RGB", (400, 400), (75, 75, 75))
        brush = ImageDraw.Draw(patterned)
        for x in range(0, 400, 12):
            for y in range(0, 400, 12):
                if (x // 12 + y // 12) % 2:
                    brush.rectangle((x, y, x + 11, y + 11), fill=(175, 175, 175))
        results = []
        for photo in (flat, patterned):
            output = io.BytesIO()
            photo.save(output, format="PNG")
            response = client.post(
                "/api/screen",
                data={"image_type": "external", "symptoms": "[]", "has_diabetes": "false"},
                files={"file": ("test.png", output.getvalue(), "image/png")},
            )
            self.assertEqual(response.status_code, 200, response.text)
            results.append(response.json())
        self.assertEqual(results[0]["triage"]["priority"], results[1]["triage"]["priority"])
        self.assertEqual(results[0]["triage"]["priority"], "informational")
        self.assertNotEqual(results[0]["quality"]["sharpness"], results[1]["quality"]["sharpness"])
        self.assertFalse(results[0]["quality"]["ok"])
        self.assertTrue(results[1]["quality"]["ok"])
        for data in results:
            self.assertEqual(data["analysis_basis"]["triage_from"], "self_reported_symptoms_and_history")
            self.assertEqual(data["analysis_basis"]["image_assessment"], "technical_quality_only")
            self.assertFalse(data["analysis_basis"]["disease_classification_available"])
            self.assertIsNone(data["triage"]["medical_diagnosis"])

    def test_ui_explains_equal_triage_results_and_resets_stale_output(self):
        markup = client.get("/").text
        self.assertIn("قد تظهر أولوية التوجيه نفسها لصور عيون مختلفة", markup)
        self.assertIn("function invalidateResult()", markup)
        self.assertIn('$("age").addEventListener("input",invalidateResult)', markup)
        self.assertIn("نتيجة الصورة: جودة تقنية فقط", markup)

    def test_invalid_image_type_rejected(self):
        response = client.post("/api/screen", data={"image_type": "unrecognized"})
        self.assertEqual(response.status_code, 422)

    def test_non_image_file_rejected(self):
        response = client.post(
            "/api/screen",
            data={"image_type": "external"},
            files={"file": ("not-eye.txt", b"not a real image", "text/plain")},
        )
        self.assertEqual(response.status_code, 422)

    def test_bad_symptom_code_rejected(self):
        response = client.post(
            "/api/screen", data={"symptoms": '["not_a_valid_code"]'}
        )
        self.assertEqual(response.status_code, 422)

    def test_oversized_file_rejected_before_decode(self):
        response = client.post(
            "/api/screen",
            files={"file": ("eye.png", b"Z" * (4 * 1024 * 1024 + 1), "image/png")},
        )
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()

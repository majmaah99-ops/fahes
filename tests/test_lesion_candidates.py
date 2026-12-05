"""Synthetic-only regression tests for visual candidate demo and mask metrics."""
import io
import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from app import app
from lesion_candidates import analyze_visual_candidates, preview_as_data_url
from tools.evaluate_lesion_masks import CLASSES, calculate_metrics, evaluate_directories, score_pair


def synthetic_fundus() -> Image.Image:
    image = Image.new("RGB", (400, 400), (165, 98, 46))
    d = ImageDraw.Draw(image)
    # Instrument-like background structure, completely synthetic.
    for x in range(20, 380, 18):
        d.line((x, 20, x + 60, 380), fill=(150, 89, 43), width=1)
    for x, y in [(110, 130), (170, 230), (260, 150)]:
        d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=(78, 23, 20))
    for x, y in [(140, 285), (275, 280)]:
        d.ellipse((x - 6, y - 6, x + 6, y + 6), fill=(239, 207, 85))
    return image


def file_bytes(photo: Image.Image) -> bytes:
    stream = io.BytesIO()
    photo.save(stream, format="PNG")
    return stream.getvalue()


class VisualCandidatesTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.photo = synthetic_fundus()

    def test_image_overlay_and_metadata_are_experimental_not_diagnostic(self):
        report, overlay, masks = analyze_visual_candidates(self.photo)
        self.assertFalse(report["model_weights_used"])
        self.assertFalse(report["clinical_lesion_detection"])
        self.assertIsNone(report["clinical_diagnosis"])
        self.assertIsNone(report["diabetes_screening_result"])
        self.assertGreaterEqual(report["dark_visual_regions"], 1)
        self.assertGreaterEqual(report["bright_visual_regions"], 1)
        self.assertLessEqual(report["displayed_visual_regions"], 24)
        self.assertEqual(overlay.size, (400, 400))
        self.assertEqual(masks["dark"].size, overlay.size)
        self.assertEqual(masks["bright"].size, overlay.size)
        self.assertTrue(preview_as_data_url(overlay).startswith("data:image/png;base64,"))

    def test_flat_image_reports_no_regions_not_normal_disease_status(self):
        flat = Image.new("RGB", (400, 400), (165, 98, 46))
        report, _, _ = analyze_visual_candidates(flat)
        self.assertEqual(report["total_visual_regions"], 0)
        self.assertIsNone(report["clinical_diagnosis"])

    def test_very_small_photo_is_rejected(self):
        with self.assertRaises(ValueError):
            analyze_visual_candidates(Image.new("RGB", (100, 100)))

    def test_api_requires_acknowledgment_and_fundus(self):
        data = file_bytes(self.photo)
        denied = self.client.post(
            "/api/research/visual-candidates",
            data={"image_type": "fundus", "research_acknowledgement": "false"},
            files={"file": ("synthetic.png", data, "image/png")},
        )
        self.assertEqual(denied.status_code, 403)
        denied_type = self.client.post(
            "/api/research/visual-candidates",
            data={"image_type": "external", "research_acknowledgement": "true"},
            files={"file": ("synthetic.png", data, "image/png")},
        )
        self.assertEqual(denied_type.status_code, 422)

    def test_valid_synthetic_image_returns_region_preview(self):
        response = self.client.post(
            "/api/research/visual-candidates",
            data={"image_type": "fundus", "research_acknowledgement": "true"},
            files={"file": ("synthetic.png", file_bytes(self.photo), "image/png")},
        )
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        report = body["visual_analysis"]
        self.assertEqual(report["method"], "local_contrast_and_shape_rules_not_trained_ai")
        self.assertFalse(body["trained_lesion_model_available"])
        self.assertTrue(body["annotated_preview"].startswith("data:image/png;base64,"))
        self.assertFalse(body["technical_quality"]["anatomy_verified"])
        self.assertTrue(body["disclaimer"])

    def test_ui_prominently_distinguishes_visual_candidates_from_ml(self):
        text = self.client.get("/").text
        self.assertIn('id="visual-run"', text)
        self.assertIn("قواعد معالجة صور غير مدرّبة", text)
        self.assertIn("/api/research/visual-candidates", text)
        self.assertIn('id="visual-ack"', text)


class SegmentationMetricsTests(unittest.TestCase):
    def test_known_pixel_counts_and_null_for_no_positives(self):
        truth = Image.new("L", (3, 2), 0)
        prediction = Image.new("L", (3, 2), 0)
        truth.putpixel((0, 0), 255)
        truth.putpixel((1, 0), 255)
        prediction.putpixel((0, 0), 255)
        prediction.putpixel((2, 0), 255)
        count = score_pair(prediction, truth)
        self.assertEqual(count, {"tp": 1, "fp": 1, "fn": 1, "tn": 3})
        metrics = calculate_metrics(count)
        self.assertEqual(metrics["sensitivity_recall"], 0.5)
        self.assertEqual(metrics["precision"], 0.5)
        self.assertEqual(metrics["dice"], 0.5)
        self.assertEqual(metrics["iou"], round(1 / 3, 6))
        self.assertIsNone(calculate_metrics({"tp": 0, "fp": 0, "fn": 0, "tn": 6})["sensitivity_recall"])

    def test_evaluator_requires_all_exact_matching_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            expected = root / "reference"
            predicted = root / "model"
            for lesion in CLASSES:
                (expected / lesion).mkdir(parents=True)
                (predicted / lesion).mkdir(parents=True)
                im = Image.new("L", (8, 8), 0)
                im.putpixel((2, 3), 255)
                im.save(expected / lesion / "case1.png")
                im.save(predicted / lesion / "case1.png")
            result = evaluate_directories(expected, predicted)
            self.assertTrue(result["does_not_establish_clinical_screening_safety"])
            for lesion in CLASSES:
                self.assertEqual(result["classes"][lesion]["dice"], 1.0)
                self.assertEqual(result["classes"][lesion]["images"], 1)
            (predicted / "MA" / "case1.png").unlink()
            with self.assertRaises(ValueError):
                evaluate_directories(expected, predicted)


if __name__ == "__main__":
    unittest.main()

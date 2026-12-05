"""Regression checks for Vercel's lightweight quality implementation."""
import unittest
from PIL import Image, ImageDraw
from eye_quality_pillow import assess_photo_quality_image


class PillowQualityTests(unittest.TestCase):
    def test_flat_image_is_not_trusted(self):
        q = assess_photo_quality_image(Image.new("RGB", (400, 400), (120, 120, 120)), "external")
        self.assertFalse(q["ok"])
        self.assertFalse(q["anatomy_verified"])
        self.assertEqual(q["quality_rule"], "experimental_pillow_v2")

    def test_pattern_can_pass_heuristic_without_anatomy_claim(self):
        im = Image.new("RGB", (450, 450), (80, 80, 80))
        draw = ImageDraw.Draw(im)
        for x in range(0, 450, 12):
            for y in range(0, 450, 12):
                if (x // 12 + y // 12) % 2:
                    draw.rectangle((x, y, x + 11, y + 11), fill=(175, 175, 175))
        q = assess_photo_quality_image(im, "external")
        self.assertTrue(q["ok"])
        self.assertFalse(q["anatomy_verified"])

    def test_empty_fundus_is_rejected(self):
        q = assess_photo_quality_image(Image.new("RGB", (450, 450), (0, 0, 0)), "fundus")
        self.assertFalse(q["ok"])

    def test_invalid_type_is_not_silently_accepted(self):
        with self.assertRaises(ValueError):
            assess_photo_quality_image(Image.new("RGB", (500, 500)), "unknown")


if __name__ == "__main__":
    unittest.main()

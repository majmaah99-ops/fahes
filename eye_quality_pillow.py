"""Lightweight, experimental technical image checks using Pillow only.

No NumPy or OpenCV runtime dependency. This does not verify that an image
contains an eye, and it is not validated for clinical use.
"""
from __future__ import annotations

from PIL import Image, ImageFilter, ImageOps

WORK_SIZE = 512
MIN_SOURCE_SIDE = 320


def assess_photo_quality_image(photo: Image.Image, image_type: str) -> dict:
    """Approximate brightness, highlights and sharpness of supplied image.

    This is a quality *heuristic*, not a disease classifier. Its numerical
    sharpness scores are not interchangeable with legacy OpenCV metrics.
    """
    if image_type not in {"external", "fundus"}:
        raise ValueError("image_type must be external or fundus")
    if not isinstance(photo, Image.Image):
        raise ValueError("Expected a Pillow image")
    width, height = photo.size
    if width < 1 or height < 1:
        raise ValueError("Empty image")

    image = ImageOps.grayscale(photo)
    if max(width, height) > WORK_SIZE:
        image.thumbnail((WORK_SIZE, WORK_SIZE), Image.Resampling.BOX)
    sw, sh = image.size
    x0, y0 = int(sw * .1), int(sh * .1)
    x1, y1 = max(x0 + 1, int(sw * .9)), max(y0 + 1, int(sh * .9))
    region = image.crop((x0, y0, x1, y1))
    pixels = list(region.getdata())

    if image_type == "fundus":
        valid = [i for i, p in enumerate(pixels) if p > 20]
        coverage = len(valid) / max(1, len(pixels))
    else:
        valid = list(range(len(pixels)))
        coverage = 1.0

    if valid:
        light = [pixels[i] for i in valid]
        brightness = sum(light) / len(light)
        highlight = sum(p >= 248 for p in light) / len(light)
        # Edge variance is an exposure-independent-ish proxy for detail.
        # An exact-shape score is NOT guaranteed across photo devices.
        edges = list(region.filter(ImageFilter.FIND_EDGES).getdata())
        # FIND_EDGES adds synthetic high-value pixels at region boundaries.
        # Exclude a 2-pixel border so a flat photo cannot pass from them.
        rw, rh = region.size
        inner = [
            i for i in valid
            if 2 <= i % rw < rw - 2 and 2 <= i // rw < rh - 2
        ]
        if inner:
            edge_mean = sum(edges[i] for i in inner) / len(inner)
            sharpness = sum((edges[i] - edge_mean) ** 2 for i in inner) / len(inner)
        else:
            sharpness = 0.0
    else:
        brightness, highlight, sharpness = 0.0, 0.0, 0.0

    warnings = []
    if min(width, height) < MIN_SOURCE_SIDE:
        warnings.append("دقة الصورة منخفضة؛ اقترب من العين دون فلاش قوي.")
    if brightness < 45:
        warnings.append("الإضاءة منخفضة؛ أعد التصوير في ضوء موزع.")
    if brightness > 215 or highlight > .25:
        warnings.append("إضاءة مفرطة أو انعكاس قوي؛ تجنب الفلاش المباشر.")
    if sharpness < 35:
        warnings.append("التفاصيل تبدو غير حادة؛ ثبّت الهاتف وأعد التركيز.")
    if image_type == "fundus" and coverage < .25:
        warnings.append("المنطقة الظاهرة صغيرة أو مظلمة؛ تأكد من المحاذاة.")

    return {
        "ok": not warnings,
        "brightness": round(brightness, 1),
        "sharpness": round(sharpness, 1),
        "highlight_fraction": round(highlight, 3),
        "visible_fraction": round(coverage, 3),
        "source_width": width,
        "source_height": height,
        "warnings": warnings,
        "quality_rule": "experimental_pillow_v2",
        "anatomy_verified": False,
    }

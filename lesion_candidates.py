"""Research-only retinal visual-candidate explorer; NOT a disease detector.

Purpose:
- Highlight small, locally dark and locally bright *visual structures* in
  color fundus photographs for human review and synthetic image QA.
- Provide reproducible binary masks so this heuristic can be evaluated
  against separate, expert-labelled segmentation datasets.

It has NO trained lesion weights, cannot identify lesion pathology, cannot
diagnose or screen for diabetes/DR, and may mark vessels, normal disc borders,
reflections, compression artifacts, or miss true microaneurysms.
"""
from __future__ import annotations

import base64
import io
from collections import deque

from PIL import Image, ImageDraw, ImageFilter

ANALYSIS_SIZE = 512
MAX_CANDIDATES = 24
RULE_VERSION = "visual_local_contrast_heuristic_v1"

KINDS = {
    "dark": "مناطق داكنة صغيرة — ليست كشفًا للنزوف أو التوسعات الدقيقة",
    "bright": "مناطق فاتحة موضعية — ليست كشفًا للترسبات أو البقع القطنية",
}


def _component_candidates(
    mask: bytearray, width: int, height: int,
    *, min_area: int, max_area: int, label: str, accepted_mask: bytearray,
) -> list[dict]:
    """Find compact components and reject elongated lines/broad structures."""
    candidates: list[dict] = []
    for offset in range(width * height):
        if not mask[offset]:
            continue
        mask[offset] = 0
        todo = [offset]
        n = 0
        members = []
        min_x = max_x = offset % width
        min_y = max_y = offset // width
        while todo:
            idx = todo.pop()
            n += 1
            members.append(idx)
            x, y = idx % width, idx // width
            if x < min_x: min_x = x
            if x > max_x: max_x = x
            if y < min_y: min_y = y
            if y > max_y: max_y = y
            for next_pos in (
                idx - 1 if x else -1,
                idx + 1 if x < width - 1 else -1,
                idx - width if y else -1,
                idx + width if y < height - 1 else -1,
            ):
                if next_pos >= 0 and mask[next_pos]:
                    mask[next_pos] = 0
                    todo.append(next_pos)
        bw, bh = max_x - min_x + 1, max_y - min_y + 1
        if not (min_area <= n <= max_area):
            continue
        if max(bw, bh) > min(bw, bh) * 2.5:
            continue
        if n / max(1, bw * bh) < 0.33:
            continue
        for member in members:
            accepted_mask[member] = 255
        # Do not present a probability: the heuristic is uncalibrated.
        candidates.append({
            "kind": label,
            "x": (min_x + max_x) // 2,
            "y": (min_y + max_y) // 2,
            "bbox": [min_x, min_y, max_x, max_y],
            "area_px": n,
        })
    candidates.sort(key=lambda item: (-item["area_px"], item["y"], item["x"]))
    return candidates


def analyze_visual_candidates(photo: Image.Image) -> tuple[dict, Image.Image, dict[str, Image.Image]]:
    """Return a visual candidate report, annotated preview and binary masks."""
    if not isinstance(photo, Image.Image):
        raise ValueError("يجب إرسال صورة سليمة.")
    original_width, original_height = photo.size
    if min(photo.size) < 320:
        raise ValueError("دقة الصورة أقل من 320 بكسل؛ لا يمكن عرض مناطق مرشحة.")
    image = photo.convert("RGB").copy()
    image.thumbnail((ANALYSIS_SIZE, ANALYSIS_SIZE), Image.Resampling.LANCZOS)
    width, height = image.size
    raw = list(image.getdata())
    r, g, b = image.split()
    local_red = list(r.filter(ImageFilter.GaussianBlur(radius=8)).getdata())
    local_green = list(g.filter(ImageFilter.GaussianBlur(radius=8)).getdata())
    dark_mask = bytearray(width * height)
    bright_mask = bytearray(width * height)

    # Ignore likely camera-frame boundary and near-black retinal background.
    left, right = int(width * .07), int(width * .93)
    top, bottom = int(height * .07), int(height * .93)
    for y in range(top, bottom):
        offset = y * width
        for x in range(left, right):
            i = offset + x
            red, green, blue = raw[i]
            bg_r, bg_g = local_red[i], local_green[i]
            if bg_r < 75 or bg_g < 28 or red < 15:
                continue
            dark_mask[i] = int(
                bg_g - green >= 19
                and bg_r - red >= 11
                and red >= green * 1.08
            )
            bright_mask[i] = int(
                green - bg_g >= 24
                and red - bg_r >= 18
                and red >= green * 1.03
                and red >= 125
            )

    dark_display = bytearray(width * height)
    bright_display = bytearray(width * height)
    # These are visual-region masks, NOT expert lesion segmentations.
    dark = _component_candidates(dark_mask, width, height,
                                 min_area=3, max_area=240, label="dark", accepted_mask=dark_display)
    bright = _component_candidates(bright_mask, width, height,
                                   min_area=4, max_area=500, label="bright", accepted_mask=bright_display)
    all_regions = sorted(dark + bright, key=lambda item: (-item["area_px"], item["kind"]))
    visible = all_regions[:MAX_CANDIDATES]

    overlay = image.copy()
    drawing = ImageDraw.Draw(overlay)
    for region in visible:
        x0, y0, x1, y1 = region["bbox"]
        color = "#24d7ec" if region["kind"] == "dark" else "#ffdd49"
        margin = 5
        drawing.ellipse((max(0, x0 - margin), max(0, y0 - margin),
                         min(width - 1, x1 + margin), min(height - 1, y1 + margin)),
                        outline=color, width=2)

    result = {
        "algorithm": RULE_VERSION,
        "method": "local_contrast_and_shape_rules_not_trained_ai",
        "model_weights_used": False,
        "clinical_lesion_detection": False,
        "clinical_diagnosis": None,
        "diabetes_screening_result": None,
        "source_dimensions": [original_width, original_height],
        "analysis_dimensions": [width, height],
        "dark_visual_regions": len(dark),
        "bright_visual_regions": len(bright),
        "total_visual_regions": len(all_regions),
        "displayed_visual_regions": len(visible),
        "regions": visible,
        "labels": KINDS,
        "warning": (
            "دوائر مرئية ناتجة عن قواعد تباين شكلية غير مدربة. لا تحدد النزف أو "
            "التوسعات الدقيقة أو الإفرازات ولا تنفي المرض عند غيابها. "
            "تحتاج النتائج إلى تحقق مقابل أقنعة خبراء قبل أي استخدام صحي."
        ),
    }
    masks = {
        "dark": Image.frombytes("L", (width, height), bytes(dark_display)),
        "bright": Image.frombytes("L", (width, height), bytes(bright_display)),
    }
    return result, overlay, masks


def preview_as_data_url(image: Image.Image) -> str:
    output = io.BytesIO()
    image.save(output, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(output.getvalue()).decode("ascii")

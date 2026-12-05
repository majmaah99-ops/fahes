"""Evaluate *future trained lesion segmentation* masks vs independent expert labels.

This does not claim that the current local-contrast visual candidate explorer
is a medical lesion segmenter. It accepts MA/HE/EX/SE masks only after a
separate trained model has produced explicit matching predictions.

Usage:
  python tools/evaluate_lesion_masks.py --truth data/test_labels \
      --predictions out/test_predictions --out qa/lesion_metrics.json

Expected folder layout on both sides:
  ROOT/MA/<image_stem>.png
  ROOT/HE/<image_stem>.png
  ROOT/EX/<image_stem>.png
  ROOT/SE/<image_stem>.png

Do not use training images as test images. Keep patient identities disjoint,
track datasets/versions and predeclare thresholds before final scoring.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image

CLASSES = ("MA", "HE", "EX", "SE")


def score_pair(predicted: Image.Image, expected: Image.Image) -> dict[str, int]:
    if predicted.size != expected.size:
        raise ValueError("Predicted/ground-truth mask dimensions differ")
    pred = predicted.convert("L").tobytes()
    truth = expected.convert("L").tobytes()
    totals = {"tp": 0, "fp": 0, "fn": 0, "tn": 0}
    for a, b in zip(pred, truth):
        if a > 127 and b > 127:
            totals["tp"] += 1
        elif a > 127 and b <= 127:
            totals["fp"] += 1
        elif a <= 127 and b > 127:
            totals["fn"] += 1
        else:
            totals["tn"] += 1
    return totals


def safe_ratio(n: int, d: int) -> float | None:
    return round(n / d, 6) if d else None


def calculate_metrics(totals: dict[str, int]) -> dict:
    t, f, n, z = (totals[k] for k in ("tp", "fp", "fn", "tn"))
    return {
        "precision": safe_ratio(t, t + f),
        "sensitivity_recall": safe_ratio(t, t + n),
        "specificity": safe_ratio(z, z + f),
        "dice": safe_ratio(2 * t, 2 * t + f + n),
        "iou": safe_ratio(t, t + f + n),
        "positive_pixels": t + n,
        "predicted_positive_pixels": t + f,
        "confusion": dict(totals),
    }


def evaluate_directories(truth: Path, predictions: Path) -> dict:
    output = {
        "evaluation": "pixel_level_lesion_masks_on_independent_test_set",
        "no_data_leakage_verified_automatically": False,
        "does_not_establish_clinical_screening_safety": True,
        "classes": {},
    }
    for lesion in CLASSES:
        truth_dir = truth / lesion
        pred_dir = predictions / lesion
        true_files = {x.name: x for x in truth_dir.glob("*.png")}
        pred_files = {x.name: x for x in pred_dir.glob("*.png")}
        if not true_files or true_files.keys() != pred_files.keys():
            raise ValueError(
                f"{lesion}: missing labels/predictions or unmatched filenames; "
                "all masks must be paired with exact matching names."
            )
        totals = dict.fromkeys(("tp", "fp", "fn", "tn"), 0)
        for name in sorted(true_files):
            with Image.open(true_files[name]) as expected, Image.open(pred_files[name]) as predicted:
                counts = score_pair(predicted, expected)
            for key, value in counts.items():
                totals[key] += value
        output["classes"][lesion] = {"images": len(true_files), **calculate_metrics(totals)}
    return output


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--truth", type=Path, required=True)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = evaluate_directories(args.truth, args.predictions)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

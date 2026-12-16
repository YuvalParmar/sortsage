#!/usr/bin/env python3
"""Waste Recognition Accuracy Test Harness for SortSage

Evaluates the YOLOv8 ONNX model against labeled test images.
"""

import json
import sys
from pathlib import Path
from typing import Any

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from PIL import Image

from vision.onnx_model import ONNXMaterialClassifier


class RecognitionTestHarness:
    def __init__(
        self,
        model_path="models/best.onnx",
        ground_truth_path="tests/test_images/ground_truth.json",
    ):
        self.classifier = ONNXMaterialClassifier(model_path)
        self.ground_truth = self._load_ground_truth(ground_truth_path)
        self.test_images_dir = Path("tests/test_images")

    def _load_ground_truth(self, path: str) -> list[dict]:
        with open(path) as f:
            return json.load(f)["images"]

    def run_single(self, image_path: str) -> tuple:
        """Run classification on a single image with TTA."""
        full_path = self.test_images_dir / image_path
        if not full_path.exists():
            return "missing", 0.0
        image = Image.open(full_path).convert("RGB")
        return self.classifier.classify_with_tta(image)

    def run_all(self) -> list[dict]:
        """Run classification on all ground truth images."""
        results = []
        for gt in self.ground_truth:
            pred_material, confidence = self.run_single(gt["filename"])
            results.append(
                {
                    "filename": gt["filename"],
                    "expected": gt["expected_material"],
                    "predicted": pred_material,
                    "confidence": confidence,
                    "correct": pred_material == gt["expected_material"],
                }
            )
        return results

    def generate_report(self, results: list[dict]) -> dict[str, Any]:
        """Generate accuracy report with confusion matrix and per-class metrics."""
        try:
            import numpy as np
            from sklearn.metrics import classification_report, confusion_matrix
        except ImportError:
            # Fallback without sklearn
            return self._generate_simple_report(results)

        y_true = [r["expected"] for r in results]
        y_pred = [r["predicted"] for r in results]
        labels = sorted(set(y_true + y_pred))

        cm = confusion_matrix(y_true, y_pred, labels=labels)
        report = classification_report(
            y_true, y_pred, labels=labels, output_dict=True, zero_division=0
        )

        return {"confusion_matrix": cm.tolist(), "labels": labels, "report": report}

    def _generate_simple_report(self, results: list[dict]) -> dict[str, Any]:
        """Simple report without sklearn."""
        labels = sorted(
            set(r["expected"] for r in results) | set(r["predicted"] for r in results)
        )
        n = len(labels)
        cm = [[0] * n for _ in range(n)]
        label_to_idx = {l: i for i, l in enumerate(labels)}

        for r in results:
            cm[label_to_idx[r["expected"]]][label_to_idx[r["predicted"]]] += 1

        # Per-class metrics
        report = {}
        for label in labels:
            tp = sum(
                1 for r in results if r["expected"] == label and r["predicted"] == label
            )
            fp = sum(
                1 for r in results if r["expected"] != label and r["predicted"] == label
            )
            fn = sum(
                1 for r in results if r["expected"] == label and r["predicted"] != label
            )
            precision = tp / (tp + fp) if (tp + fp) > 0 else 0
            recall = tp / (tp + fn) if (tp + fn) > 0 else 0
            f1 = (
                2 * precision * recall / (precision + recall)
                if (precision + recall) > 0
                else 0
            )
            support = sum(1 for r in results if r["expected"] == label)
            report[label] = {
                "precision": precision,
                "recall": recall,
                "f1-score": f1,
                "support": support,
            }

        # Overall accuracy
        correct = sum(1 for r in results if r["correct"])
        total = len(results)
        report["accuracy"] = correct / total if total > 0 else 0
        report["macro avg"] = {
            "f1-score": sum(
                r["f1-score"] for r in report.values() if isinstance(r, dict)
            )
            / len([r for r in report.values() if isinstance(r, dict)])
        }

        return {"confusion_matrix": cm, "labels": labels, "report": report}

    def analyze_confidence_calibration(self, results: list[dict]) -> list[dict]:
        """Analyze confidence calibration - predicted confidence vs actual accuracy."""
        import numpy as np

        bins = np.linspace(0, 1, 11)
        bin_data = []
        for i in range(len(bins) - 1):
            mask = [
                (r["confidence"] >= bins[i]) and (r["confidence"] < bins[i + 1])
                for r in results
            ]
            bin_results = [r for r, m in zip(results, mask) if m]
            if bin_results:
                avg_conf = np.mean([r["confidence"] for r in bin_results])
                accuracy = np.mean([r["correct"] for r in bin_results])
                bin_data.append(
                    {
                        "bin": f"{bins[i]:.1f}-{bins[i+1]:.1f}",
                        "avg_confidence": round(avg_conf, 3),
                        "accuracy": round(accuracy, 3),
                        "count": len(bin_results),
                    }
                )
        return bin_data

    def save_error_cases(
        self, results: list[dict], output_dir="backend/tests/error_analysis"
    ):
        """Save misclassified images with predictions for manual review."""
        import os
        import shutil

        os.makedirs(output_dir, exist_ok=True)
        errors = [r for r in results if not r["correct"]]

        for err in errors:
            src = self.test_images_dir / err["filename"]
            if src.exists():
                dst_name = f"ERROR_{err['expected']}_as_{err['predicted']}_conf{err['confidence']:.2f}_{src.name}"
                dst = Path(output_dir) / dst_name
                shutil.copy2(src, dst)

        print(f"Saved {len(errors)} error cases to {output_dir}")


def main():
    harness = RecognitionTestHarness()
    results = harness.run_all()
    report = harness.generate_report(results)

    print("=== Waste Recognition Accuracy Report ===")
    print(f"Total images tested: {len(results)}")
    print(f"Overall Accuracy: {report['report']['accuracy']:.2%}")
    print()

    print("Per-class metrics:")
    for label in report["labels"]:
        if label in report["report"] and isinstance(report["report"][label], dict):
            m = report["report"][label]
            print(
                f"  {label:15s}: P={m['precision']:.2f} R={m['recall']:.2f} F1={m['f1-score']:.2f} (n={int(m['support'])})"
            )

    print()
    print("Confusion Matrix:")
    print(f"  Labels: {report['labels']}")
    for i, row in enumerate(report["confusion_matrix"]):
        print(f"  {report['labels'][i]:15s}: {row}")

    # Confidence calibration
    print()
    print("Confidence Calibration:")
    cal = harness.analyze_confidence_calibration(results)
    for b in cal:
        print(
            f"  {b['bin']:>8s}: avg_conf={b['avg_confidence']:.2f} accuracy={b['accuracy']:.2f} n={b['count']}"
        )

    # Save error cases
    harness.save_error_cases(results)

    # Return exit code based on accuracy
    return 0 if report["report"]["accuracy"] > 0.5 else 1


if __name__ == "__main__":
    sys.exit(main())

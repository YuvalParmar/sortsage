# Test Waste Recognition with Real Photos Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create a test suite and validation pipeline to evaluate the YOLOv8 ONNX waste recognition model against real waste photos, establishing baseline accuracy metrics.

**Architecture:** Build a test harness that loads real waste images, runs them through the existing ONNXMaterialClassifier, and compares predictions against ground truth labels. Generate a confusion matrix and per-class accuracy report.

**Tech Stack:** Python, ONNX Runtime, OpenCV/PIL for image loading, scikit-learn for metrics, pytest for test framework

**Spec:** This plan implements the first priority task from user request: "test with real waste photos"

## Global Constraints

- Model path: `backend/models/waste_yolov8.onnx` (RealWaste dataset trained YOLOv8)
- Classifier: `backend/vision/onnx_model.py::ONNXMaterialClassifier`
- Target classes: plastic, metal, organic, glass, paper, textile, e_waste, hazardous, unknown
- Test images should be sourced from public waste datasets or user-provided photos
- Accuracy target: >80% overall, >70% per major class (plastic, metal, organic)

## Review Focus

| Input Condition | Expected Behavior |
|-----------------|-------------------|
| Blurry/low-light photos | Graceful degradation to "unknown" or low confidence, not wrong high-confidence predictions |
| Multiple items in frame | Detect primary item or return multiple detections via `classify_detailed()` |
| Non-waste objects (hands, backgrounds) | Should not classify as waste materials with high confidence |
| Edge cases (crushed cans, transparent bottles) | Reasonable classification or low confidence fallback |
| Class imbalance in test set | Report per-class metrics, not just overall accuracy |

---

### Task 1: Create Test Image Dataset Structure

**Files:**
- Create: `backend/tests/test_images/README.md`
- Create: `backend/tests/test_images/plastic/*.jpg`
- Create: `backend/tests/test_images/metal/*.jpg`
- Create: `backend/tests/test_images/organic/*.jpg`
- Create: `backend/tests/test_images/glass/*.jpg`
- Create: `backend/tests/test_images/paper/*.jpg`
- Create: `backend/tests/test_images/ground_truth.json`

**Interfaces:**
- Consumes: None (setup task)
- Produces: Directory structure with labeled test images and ground truth JSON

- [ ] **Step 1: Create test directory structure**

```bash
mkdir -p backend/tests/test_images/{plastic,metal,organic,glass,paper,textile,e_waste,hazardous}
```

- [ ] **Step 2: Create ground truth JSON schema**

```json
{
  "images": [
    {"filename": "plastic/bottle_1.jpg", "expected_material": "plastic", "expected_polymer": "1", "notes": "clear PET water bottle"},
    {"filename": "metal/can_1.jpg", "expected_material": "metal", "expected_subtype": "aluminum", "notes": "soda can"}
  ]
}
```

- [ ] **Step 3: Document image sourcing strategy in README.md**

Source from: RealWaste dataset, TACO dataset, or user-captured photos. Minimum 10 images per major class (plastic, metal, organic), 5 per minor class.

- [ ] **Step 4: Commit test structure**

```bash
git add backend/tests/test_images/
git commit -m "test: add test image directory structure and ground truth schema"
```

---

### Task 2: Build Test Harness Script

**Files:**
- Create: `backend/tests/test_recognition_accuracy.py`

**Interfaces:**
- Consumes: `backend/vision/onnx_model.py::ONNXMaterialClassifier.classify()`, `backend/tests/test_images/ground_truth.json`
- Produces: Console output with confusion matrix, per-class precision/recall/F1, overall accuracy

- [ ] **Step 1: Write failing test for test harness import**

```python
# backend/tests/test_recognition_accuracy.py
def test_harness_imports():
    from tests.test_recognition_accuracy import RecognitionTestHarness
    harness = RecognitionTestHarness()
    assert harness is not None
```

Run: `pytest backend/tests/test_recognition_accuracy.py::test_harness_imports -v`
Expected: FAIL (module doesn't exist)

- [ ] **Step 2: Implement RecognitionTestHarness class**

```python
class RecognitionTestHarness:
    def __init__(self, model_path="backend/models/waste_yolov8.onnx", ground_truth_path="backend/tests/test_images/ground_truth.json"):
        self.classifier = ONNXMaterialClassifier(model_path)
        self.ground_truth = self._load_ground_truth(ground_truth_path)
    
    def _load_ground_truth(self, path):
        import json
        with open(path) as f:
            return json.load(f)["images"]
    
    def run_single(self, image_path):
        from PIL import Image
        image = Image.open(image_path).convert("RGB")
        return self.classifier.classify(image)
    
    def run_all(self):
        results = []
        for gt in self.ground_truth:
            pred_material, confidence = self.run_single(f"backend/tests/test_images/{gt['filename']}")
            results.append({
                "filename": gt["filename"],
                "expected": gt["expected_material"],
                "predicted": pred_material,
                "confidence": confidence,
                "correct": pred_material == gt["expected_material"]
            })
        return results
    
    def generate_report(self, results):
        from sklearn.metrics import confusion_matrix, classification_report
        import numpy as np
        
        y_true = [r["expected"] for r in results]
        y_pred = [r["predicted"] for r in results]
        labels = sorted(set(y_true + y_pred))
        
        cm = confusion_matrix(y_true, y_pred, labels=labels)
        report = classification_report(y_true, y_pred, labels=labels, output_dict=True)
        
        return {"confusion_matrix": cm.tolist(), "labels": labels, "report": report}
```

- [ ] **Step 3: Add main entry point**

```python
if __name__ == "__main__":
    harness = RecognitionTestHarness()
    results = harness.run_all()
    report = harness.generate_report(results)
    
    print("=== Recognition Accuracy Report ===")
    print(f"Overall Accuracy: {report['report']['accuracy']:.2%}")
    print("\nPer-class metrics:")
    for label in report['labels']:
        if label in report['report']:
            m = report['report'][label]
            print(f"  {label}: P={m['precision']:.2f} R={m['recall']:.2f} F1={m['f1-score']:.2f} (n={int(m['support'])})")
    
    print("\nConfusion Matrix:")
    print(f"  Labels: {report['labels']}")
    for i, row in enumerate(report['confusion_matrix']):
        print(f"  {report['labels'][i]}: {row}")
```

- [ ] **Step 4: Run test to verify it works**

Run: `python backend/tests/test_recognition_accuracy.py`
Expected: Runs without error, prints accuracy report (will show low accuracy until images added)

- [ ] **Step 5: Add pytest integration test**

```python
def test_accuracy_above_threshold():
    harness = RecognitionTestHarness()
    results = harness.run_all()
    report = harness.generate_report(results)
    
    # Minimum thresholds - adjust after baseline established
    assert report['report']['accuracy'] > 0.5, f"Overall accuracy too low: {report['report']['accuracy']:.2%}"
    
    # Check major classes have reasonable recall
    for cls in ["plastic", "metal", "organic"]:
        if cls in report['report']:
            assert report['report'][cls]['recall'] > 0.4, f"{cls} recall too low: {report['report'][cls]['recall']:.2%}"
```

Run: `pytest backend/tests/test_recognition_accuracy.py::test_accuracy_above_threshold -v`
Expected: FAIL initially (no test images), will pass after Task 3

- [ ] **Step 6: Commit test harness**

```bash
git add backend/tests/test_recognition_accuracy.py
git commit -m "test: add waste recognition accuracy test harness"
```

---

### Task 3: Populate Test Images and Establish Baseline

**Files:**
- Modify: `backend/tests/test_images/` (add actual images)
- Modify: `backend/tests/test_images/ground_truth.json` (add labels)

**Interfaces:**
- Consumes: Test images from public datasets or user collection
- Produces: Baseline accuracy metrics for current model

- [ ] **Step 1: Download/collect test images**

Source options:
- RealWaste dataset (Vietnamese waste classification) - matches model training
- TACO dataset (Trash Annotations in Context)
- Custom photos of common waste items

Download minimum 10 images per class: plastic, metal, organic, glass, paper

```bash
# Example: Create placeholder structure
# User should replace with real images
```

- [ ] **Step 2: Label images in ground_truth.json**

```json
{
  "images": [
    {"filename": "plastic/pet_bottle_1.jpg", "expected_material": "plastic", "expected_polymer": "1", "notes": "clear PET bottle"},
    {"filename": "plastic/hdpe_jug_1.jpg", "expected_material": "plastic", "expected_polymer": "2", "notes": "milk jug"},
    {"filename": "metal/aluminum_can_1.jpg", "expected_material": "metal", "expected_subtype": "aluminum", "notes": "soda can"},
    {"filename": "organic/food_scraps_1.jpg", "expected_material": "organic", "notes": "vegetable peels"},
    {"filename": "glass/glass_bottle_1.jpg", "expected_material": "glass", "notes": "wine bottle"}
  ]
}
```

- [ ] **Step 3: Run baseline evaluation**

Run: `python backend/tests/test_recognition_accuracy.py`
Expected: Prints baseline accuracy metrics

- [ ] **Step 4: Document baseline results**

Create: `docs/recognition_baseline_2026-12-15.md` with:
- Overall accuracy
- Per-class precision/recall/F1
- Confusion matrix
- Notable failure cases

- [ ] **Step 5: Commit baseline**

```bash
git add backend/tests/test_images/ docs/recognition_baseline_2026-12-15.md
git commit -m "test: add baseline test images and document initial accuracy"
```

---

### Task 4: Add Detailed Analysis Features

**Files:**
- Modify: `backend/tests/test_recognition_accuracy.py`

**Interfaces:**
- Consumes: Existing test harness
- Produces: Enhanced reports with confidence analysis, error visualization

- [ ] **Step 1: Add confidence calibration analysis**

```python
def analyze_confidence_calibration(self, results):
    """Plot reliability diagram - predicted confidence vs actual accuracy."""
    import numpy as np
    
    bins = np.linspace(0, 1, 11)
    bin_data = []
    for i in range(len(bins)-1):
        mask = [(r["confidence"] >= bins[i]) and (r["confidence"] < bins[i+1]) for r in results]
        bin_results = [r for r, m in zip(results, mask) if m]
        if bin_results:
            avg_conf = np.mean([r["confidence"] for r in bin_results])
            accuracy = np.mean([r["correct"] for r in bin_results])
            bin_data.append({"bin": f"{bins[i]:.1f}-{bins[i+1]:.1f}", "avg_confidence": avg_conf, "accuracy": accuracy, "count": len(bin_results)})
    return bin_data
```

- [ ] **Step 2: Add error case visualization**

```python
def save_error_cases(self, results, output_dir="backend/tests/error_analysis"):
    """Save misclassified images with predictions for manual review."""
    import os
    import shutil
    from PIL import Image, ImageDraw, ImageFont
    
    os.makedirs(output_dir, exist_ok=True)
    errors = [r for r in results if not r["correct"]]
    
    for err in errors:
        src = f"backend/tests/test_images/{err['filename']}"
        dst = f"{output_dir}/ERROR_{err['expected']}_as_{err['predicted']}_conf{err['confidence']:.2f}_{os.path.basename(err['filename'])}"
        shutil.copy2(src, dst)
    
    print(f"Saved {len(errors)} error cases to {output_dir}")
```

- [ ] **Step 3: Run enhanced analysis**

Run: `python backend/tests/test_recognition_accuracy.py`
Expected: Generates error_analysis folder with misclassified images

- [ ] **Step 4: Commit enhancements**

```bash
git add backend/tests/test_recognition_accuracy.py
git commit -m "test: add confidence calibration and error case analysis"
```

---

## Execution Handoff

**Plan complete and saved to `docs/superpowers/plans/2026-12-15-test-waste-recognition-real-photos.md`. Please review the plan. Which execution approach would you prefer?**

- **Subagent-driven** - A fresh subagent implements each task and a fresh reviewer checks it before the next one starts, then a whole-branch review at the end. Most thorough; costs a fresh context per task and per review.
- **Native** - I implement every task myself in this session, the way this harness runs work, then one fresh reviewer on the most capable model checks the whole branch. Cheapest and fastest; no independent review until the end. Runs well with a mid-tier session model, since the plan carries the design.

**For this plan I recommend Native, because the tasks are sequential (each depends on the previous), the test harness is straightforward Python code, and the main work is collecting/labeling real images which requires human input anyway. Does the plan capture what you want, and which approach should we use?**
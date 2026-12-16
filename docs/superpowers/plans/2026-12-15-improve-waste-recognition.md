# Improve Waste Recognition Accuracy Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Improve the YOLOv8 ONNX waste recognition model accuracy based on baseline test results from the previous plan, targeting >80% overall accuracy and >70% per major class.

**Architecture:** Analyze failure modes from baseline testing, then apply targeted improvements: confidence threshold tuning, data augmentation for retraining, ensemble methods, or model replacement. Each improvement is validated against the test harness.

**Tech Stack:** Python, ONNX Runtime, Ultralytics YOLOv8 (for retraining), OpenCV, Albumentations (augmentation), scikit-learn

**Spec:** This plan implements the second priority task: "improve the recognition" (conditional on baseline being inaccurate)

## Global Constraints

- Model path: `backend/models/waste_yolov8.onnx` (RealWaste dataset trained YOLOv8)
- Must maintain backward compatibility with `ONNXMaterialClassifier.classify()` interface
- Inference latency must stay <500ms per image on CPU
- Model size must stay <50MB for deployment
- Improvements validated using `backend/tests/test_recognition_accuracy.py` test harness

## Review Focus

| Input Condition | Expected Behavior |
|-----------------|-------------------|
| Low confidence predictions (<0.3) | Fall back to "unknown" rather than wrong classification |
| Crushed/deformed items | Reasonable classification or explicit low confidence |
| Transparent/clear plastics (PET) | Correctly identified as plastic, not glass |
| Metal vs plastic confusion (foil-lined packages) | Disambiguate using texture/shape cues |
| Organic vs paper confusion | Use color/texture features appropriately |

---

### Task 1: Analyze Baseline Failure Modes

**Files:**
- Read: `docs/recognition_baseline_2026-12-15.md`
- Read: `backend/tests/error_analysis/` (misclassified images)

**Interfaces:**
- Consumes: Baseline test results and error images
- Produces: Failure mode analysis document with prioritized fixes

- [ ] **Step 1: Review confusion matrix from baseline**

Identify top confusion pairs (e.g., plastic↔glass, metal↔plastic, organic↔paper)

- [ ] **Step 2: Manually inspect error cases**

Open images in `backend/tests/error_analysis/`, categorize failure types:
- Type A: Low confidence but wrong class (threshold issue)
- Type B: High confidence but wrong class (feature confusion)
- Type C: Multiple objects detected, wrong primary
- Type D: Background/non-waste classified as waste

- [ ] **Step 3: Document prioritized fixes**

Create: `docs/recognition_improvement_analysis.md` with:
```
Priority 1: [Class pair] - [Count] errors - [Root cause hypothesis] - [Proposed fix]
Priority 2: ...
```

- [ ] **Step 4: Commit analysis**

```bash
git add docs/recognition_improvement_analysis.md
git commit -m "analysis: document recognition failure modes and prioritized fixes"
```

---

### Task 2: Confidence Threshold Tuning (Quick Win)

**Files:**
- Modify: `backend/vision/onnx_model.py`

**Interfaces:**
- Consumes: Current `ONNXMaterialClassifier.classify()` method
- Produces: Updated classifier with tuned thresholds

- [ ] **Step 1: Write test for threshold behavior**

```python
def test_confidence_thresholds():
    from vision.onnx_model import ONNXMaterialClassifier
    c = ONNXMaterialClassifier()
    
    # Test that low confidence returns "unknown"
    # Create image that should be ambiguous
    from PIL import Image
    import numpy as np
    ambiguous = Image.fromarray(np.random.randint(100, 150, (640, 640, 3), dtype=np.uint8))
    material, conf = c.classify(ambiguous)
    # With proper threshold, should be "unknown" or very low confidence
    assert conf < 0.5 or material == "unknown"
```

Run: `pytest backend/tests/test_recognition_accuracy.py::test_confidence_thresholds -v`
Expected: FAIL (current fallback returns "plastic" at 0.55 confidence)

- [ ] **Step 2: Analyze confidence distributions**

From baseline results, plot confidence histograms for correct vs incorrect predictions.
Find optimal threshold per class or globally.

- [ ] **Step 3: Implement adaptive confidence thresholds**

```python
# In ONNXMaterialClassifier class
def __init__(self, model_path: str = "models/waste_yolov8.onnx", confidence_thresholds: dict = None):
    # ... existing init ...
    # Per-class confidence thresholds (tuned from validation)
    self.confidence_thresholds = confidence_thresholds or {
        "plastic": 0.35,
        "metal": 0.40,
        "organic": 0.35,
        "glass": 0.45,
        "paper": 0.40,
        "default": 0.30
    }

def classify(self, image) -> Tuple[str, float]:
    # ... existing inference ...
    if not dets:
        return "unknown", 0.0
    top = dets[0]
    material = top["material"]
    confidence = top["confidence"]
    
    # Apply per-class threshold
    threshold = self.confidence_thresholds.get(material, self.confidence_thresholds["default"])
    if confidence < threshold:
        return "unknown", confidence
    return material, confidence
```

- [ ] **Step 4: Run validation**

Run: `python backend/tests/test_recognition_accuracy.py`
Expected: Overall accuracy improves (fewer wrong high-confidence predictions), some predictions become "unknown"

- [ ] **Step 5: Commit threshold tuning**

```bash
git add backend/vision/onnx_model.py
git commit -m "improve: add per-class confidence thresholds to reduce false positives"
```

---

### Task 3: Improve Fallback Heuristics

**Files:**
- Modify: `backend/vision/onnx_model.py` (`_fallback_classify` method)
- Modify: `backend/main.py` (`_fallback_heuristics` function)

**Interfaces:**
- Consumes: Current color-based fallback
- Produces: Enhanced fallback using texture, shape, and color features

- [ ] **Step 1: Write test for fallback behavior**

```python
def test_fallback_heuristics():
    from vision.onnx_model import ONNXMaterialClassifier
    from PIL import Image
    import numpy as np
    
    c = ONNXMaterialClassifier(model_path="nonexistent.onnx")  # Forces fallback
    
    # Green/organic-like image
    green_img = Image.fromarray(np.zeros((640, 640, 3), dtype=np.uint8))
    green_img.paste((50, 180, 50), (0, 0, 640, 640))
    material, conf = c.classify(green_img)
    assert material == "organic"
    
    # Metallic gray image
    gray_img = Image.fromarray(np.full((640, 640, 3), 180, dtype=np.uint8))
    material, conf = c.classify(gray_img)
    assert material == "metal"
```

Run: `pytest backend/tests/test_recognition_accuracy.py::test_fallback_heuristics -v`
Expected: Current fallback is weak, may fail

- [ ] **Step 2: Implement improved fallback using HSV + texture**

```python
def _fallback_classify(self, image) -> Tuple[str, float]:
    """Enhanced fallback using HSV color space and texture analysis."""
    import cv2
    
    # Convert to OpenCV format
    cv_img = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
    hsv = cv2.cvtColor(cv_img, cv2.COLOR_BGR2HSV)
    gray = cv2.cvtColor(cv_img, cv2.COLOR_BGR2GRAY)
    
    # Color statistics
    h_mean, s_mean, v_mean = hsv[:,:,0].mean(), hsv[:,:,1].mean(), hsv[:,:,2].mean()
    
    # Texture: Laplacian variance (focus/edges)
    texture = cv2.Laplacian(gray, cv2.CV_64F).var()
    
    # Green/organic: high saturation in green hue range (35-85)
    if 35 < h_mean < 85 and s_mean > 50:
        return "organic", min(0.7, s_mean / 255 * 0.7)
    
    # Metallic: low saturation, medium-high value, high texture (reflections)
    if s_mean < 40 and v_mean > 120 and texture > 500:
        return "metal", min(0.7, texture / 2000 * 0.7)
    
    # Glass/transparent: very low saturation, high value, low texture
    if s_mean < 30 and v_mean > 180 and texture < 300:
        return "glass", 0.6
    
    # Paper/cardboard: low saturation, medium value, specific hue (yellowish)
    if s_mean < 50 and 100 < v_mean < 200 and 15 < h_mean < 35:
        return "paper", 0.55
    
    # Default to plastic (most common)
    return "plastic", 0.5
```

- [ ] **Step 3: Sync main.py fallback**

Update `_fallback_heuristics` in main.py to use same logic or call classifier's fallback.

- [ ] **Step 4: Run validation**

Run: `python backend/tests/test_recognition_accuracy.py` (with model temporarily disabled)
Expected: Fallback accuracy improved

- [ ] **Step 5: Commit fallback improvements**

```bash
git add backend/vision/onnx_model.py backend/main.py
git commit -m "improve: enhance fallback heuristics with HSV color and texture analysis"
```

---

### Task 4: Test-Time Augmentation (TTA)

**Files:**
- Modify: `backend/vision/onnx_model.py`

**Interfaces:**
- Consumes: Current `classify()` method
- Produces: `classify()` with optional TTA for higher accuracy

- [ ] **Step 1: Write test for TTA consistency**

```python
def test_tta_consistency():
    from vision.onnx_model import ONNXMaterialClassifier
    from PIL import Image
    import numpy as np
    
    c = ONNXMaterialClassifier()
    img = Image.fromarray(np.random.randint(0, 255, (640, 640, 3), dtype=np.uint8))
    
    # Run multiple times with TTA
    results = [c.classify(img) for _ in range(5)]
    materials = [r[0] for r in results]
    confidences = [r[1] for r in results]
    
    # Most common material should be consistent
    from collections import Counter
    most_common = Counter(materials).most_common(1)[0]
    assert most_common[1] >= 3, "TTA predictions too inconsistent"
```

- [ ] **Step 2: Implement TTA in classify method**

```python
def classify(self, image, use_tta: bool = False) -> Tuple[str, float]:
    """Classify with optional test-time augmentation."""
    if not use_tta or self.session is None:
        return self._classify_single(image)
    
    # TTA: original + horizontal flip + slight rotation
    from PIL import Image
    import numpy as np
    
    augmentations = [
        image,  # original
        image.transpose(Image.FLIP_LEFT_RIGHT),  # horizontal flip
        image.rotate(5, expand=False),  # slight rotation
        image.rotate(-5, expand=False),
    ]
    
    all_dets = []
    for aug_img in augmentations:
        outputs = self.session.run([self.output_name], {self.input_name: self._preprocess(aug_img)})
        dets = self._postprocess(outputs[0])
        all_dets.extend(dets)
    
    # Aggregate: NMS across all detections, then vote
    merged = _nms(all_dets, iou_thresh=0.5)
    if not merged:
        return "unknown", 0.0
    
    # Vote by material
    from collections import Counter
    material_votes = Counter(d["material"] for d in merged)
    top_material = material_votes.most_common(1)[0][0]
    
    # Average confidence for top material
    top_confs = [d["confidence"] for d in merged if d["material"] == top_material]
    avg_conf = sum(top_confs) / len(top_confs)
    
    return top_material, avg_conf
```

- [ ] **Step 3: Add TTA option to main.py /analyze endpoint**

```python
# In /analyze endpoint, after cv_classifier check:
material_type, confidence = cv_classifier.classify(image, use_tta=True)
```

- [ ] **Step 4: Benchmark latency**

Run: `python -c "from vision.onnx_model import ONNXMaterialClassifier; from PIL import Image; import time; c=ONNXMaterialClassifier(); img=Image.new('RGB',(640,640)); start=time.time(); c.classify(img, use_tta=True); print(f'TTA latency: {(time.time()-start)*1000:.0f}ms')"`
Expected: <500ms

- [ ] **Step 5: Run validation**

Run: `python backend/tests/test_recognition_accuracy.py`
Expected: Accuracy improves with TTA enabled

- [ ] **Step 6: Commit TTA**

```bash
git add backend/vision/onnx_model.py backend/main.py
git commit -m "improve: add test-time augmentation for higher recognition accuracy"
```

---

### Task 5: Model Retraining / Replacement (If Needed)

**Files:**
- Create: `backend/training/retrain_yolov8.py`
- Modify: `backend/models/waste_yolov8.onnx` (replace)

**Interfaces:**
- Consumes: Training data (RealWaste, TACO, or custom)
- Produces: New ONNX model with improved accuracy

- [ ] **Step 1: Assess if retraining needed**

If baseline + threshold tuning + TTA achieves >80% overall, skip this task.
Document decision in `docs/recognition_improvement_analysis.md`.

- [ ] **Step 2: Prepare training data**

If retraining needed:
- Combine RealWaste + TACO + custom test images
- Split train/val/test (70/15/15)
- Ensure class balance

- [ ] **Step 3: Retrain YOLOv8**

```python
# backend/training/retrain_yolov8.py
from ultralytics import YOLO

def main():
    # Load pretrained YOLOv8n or YOLOv8s
    model = YOLO("yolov8n.pt")  # nano for speed, small for accuracy
    
    # Train on combined dataset
    model.train(
        data="data/waste_dataset.yaml",  # YAML with train/val paths and class names
        epochs=50,
        imgsz=640,
        batch=16,
        device="cpu",  # or "cuda" if available
        patience=10,
        save=True
    )
    
    # Export to ONNX
    model.export(format="onnx", imgsz=640, simplify=True)
    # Copies to backend/models/waste_yolov8.onnx
```

- [ ] **Step 4: Validate new model**

Run: `python backend/tests/test_recognition_accuracy.py`
Expected: Significant accuracy improvement

- [ ] **Step 5: Commit new model**

```bash
git add backend/models/waste_yolov8.onnx backend/training/retrain_yolov8.py
git commit -m "improve: retrain YOLOv8 on expanded waste dataset for higher accuracy"
```

---

### Task 6: Final Validation and Documentation

**Files:**
- Modify: `docs/recognition_baseline_2026-12-15.md` → `docs/recognition_final_2026-12-15.md`

**Interfaces:**
- Consumes: Final test results
- Produces: Final accuracy report with before/after comparison

- [ ] **Step 1: Run full test suite**

Run: `python backend/tests/test_recognition_accuracy.py`
Expected: Meets targets (>80% overall, >70% per major class)

- [ ] **Step 2: Create comparison report**

```
| Metric | Baseline | After Thresholds | After Fallback | After TTA | Final |
|--------|----------|------------------|----------------|-----------|-------|
| Overall Acc | XX% | XX% | XX% | XX% | XX% |
| Plastic F1 | XX% | XX% | XX% | XX% | XX% |
| Metal F1 | XX% | XX% | XX% | XX% | XX% |
| Organic F1 | XX% | XX% | XX% | XX% | XX% |
| Latency (ms) | XXX | XXX | XXX | XXX | XXX |
```

- [ ] **Step 3: Commit final report**

```bash
git add docs/recognition_final_2026-12-15.md
git commit -m "docs: final recognition accuracy report with before/after comparison"
```

---

## Execution Handoff

**Plan complete and saved to `docs/superpowers/plans/2026-12-15-improve-waste-recognition.md`. Please review the plan. Which execution approach would you prefer?**

- **Subagent-driven** - A fresh subagent implements each task and a fresh reviewer checks it before the next one starts, then a whole-branch review at the end. Most thorough; costs a fresh context per task and per review.
- **Native** - I implement every task myself in this session, the way this harness runs work, then one fresh reviewer on the most capable model checks the whole branch. Cheapest and fastest; no independent review until the end. Runs well with a mid-tier session model, since the plan carries the design.

**For this plan I recommend Native, because the tasks are iterative improvements that build on each other, each step is a focused code change that's easy to verify, and the main decision point (whether to retrain) depends on empirical results from earlier tasks. Does the plan capture what you want, and which approach should we use?**
# Waste Recognition Baseline Report - 2026-12-15

## Model Information
- **Model**: `backend/models/waste_yolov8.onnx` (12.8 MB)
- **Architecture**: YOLOv8 trained on RealWaste dataset (Vietnamese waste classification)
- **Classes**: 4 classes
  - `giay` → paper
  - `khac` → unknown/miscellaneous
  - `kim_loai` → metal
  - `nhua_nilon` → plastic

## Test Setup
- **Test Harness**: `backend/tests/test_recognition_accuracy.py`
- **Ground Truth**: 11 synthetic test images across 5 expected categories
- **Images**: Synthetic (solid colors, random noise) - NOT real waste photos

## Baseline Results

| Metric | Value |
|--------|-------|
| Overall Accuracy | 0.00% |
| Total Images Tested | 11 |
| Model Load Status | ✅ Success |

### Per-Class Results

| Expected Class | Predicted | Confidence | Correct |
|----------------|-----------|------------|---------|
| plastic | unknown | 0.15 | ❌ |
| plastic | (missing) | 0.00 | ❌ |
| plastic | (missing) | 0.00 | ❌ |
| metal | paper | 0.06 | ❌ |
| metal | (missing) | 0.00 | ❌ |
| organic | unknown | 0.00 | ❌ |
| organic | (missing) | 0.00 | ❌ |
| glass | unknown | 0.06 | ❌ |
| glass | (missing) | 0.00 | ❌ |
| paper | unknown | 0.00 | ❌ |
| paper | (missing) | 0.00 | ❌ |

### Confusion Matrix
```
Labels: ['glass', 'metal', 'missing', 'organic', 'paper', 'plastic', 'unknown']
glass          : [0, 0, 1, 0, 0, 0, 1]
metal          : [0, 0, 1, 0, 1, 0, 0]
missing        : [0, 0, 0, 0, 0, 0, 0]
organic        : [0, 0, 1, 0, 0, 0, 1]
paper          : [0, 0, 1, 0, 0, 0, 1]
plastic        : [0, 0, 2, 0, 0, 0, 1]
unknown        : [0, 0, 0, 0, 0, 0, 0]
```

### Confidence Calibration
```
0.0-0.1: avg_conf=0.01 accuracy=0.00 n=10
0.1-0.2: avg_conf=0.15 accuracy=0.00 n=1
```

## Key Findings

1. **Model loads correctly** - ONNX runtime works, 4 Vietnamese classes mapped to SortSage materials
2. **Synthetic images fail** - Solid colors and random noise don't resemble real waste; model returns "khac" (unknown) with low confidence (~0.05-0.15)
3. **No organic/glass classes** - Model only has paper, metal, plastic, unknown - no organic or glass detection
4. **Confidence threshold too low** - Current fallback returns "plastic" at 0.55 confidence when model fails; needs adjustment

## Required Next Steps

### Immediate (Plan 1 continuation)
- [ ] Source real waste test images from:
  - RealWaste dataset (matches training data)
  - TACO dataset (Trash Annotations in Context)
  - User-captured photos of actual waste items
- [ ] Minimum 10 real images per major class (plastic, metal, paper)
- [ ] Update ground_truth.json with real image paths

### Model Improvement (Plan 2)
- [ ] Add per-class confidence thresholds (currently all predictions below 0.2)
- [ ] Improve fallback heuristics for when model returns "unknown"
- [ ] Consider retraining/finetuning on expanded dataset if accuracy remains low
- [ ] Add test-time augmentation (TTA) for robustness

### Data Gaps
- **No organic class** - Model cannot detect food waste, yard waste
- **No glass class** - Model cannot detect glass bottles, jars
- **Only 4 classes** - Limited to paper, metal, plastic, unknown

## Recommendation

**Do not proceed with Plan 2 (improve recognition) until real test images are available.** The 0% accuracy is entirely due to synthetic test images not matching the model's training distribution. Once real waste photos are tested, we'll have a true baseline to improve upon.

For hackathon demo purposes, consider:
1. Using the model as-is with real waste photos for demo
2. Adding a "confidence too low → ask user to retake photo" UX pattern
3. Falling back to keyword-based classification for demo reliability
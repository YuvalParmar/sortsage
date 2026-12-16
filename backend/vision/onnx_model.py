"""ONNX Material Classifier for SortSage - YOLOv8 Detection (local inference)"""

import logging

import numpy as np
from PIL import Image

logger = logging.getLogger(__name__)


def _apply_tta_transforms(image, transform_type: str):
    """Apply test-time augmentation transform to image."""
    if transform_type == "original":
        return image
    elif transform_type == "flip_h":
        return image.transpose(Image.FLIP_LEFT_RIGHT)
    elif transform_type == "flip_v":
        return image.transpose(Image.FLIP_TOP_BOTTOM)
    elif transform_type == "rotate_90":
        return image.transpose(Image.ROTATE_90)
    elif transform_type == "rotate_270":
        return image.transpose(Image.ROTATE_270)
    return image


def _inverse_tta_bbox(bbox, transform_type: str, imgsz: int):
    """Inverse transform bounding box coordinates after TTA."""
    x1, y1, x2, y2 = bbox
    if transform_type == "original":
        return (x1, y1, x2, y2)
    elif transform_type == "flip_h":
        return (1 - x2, y1, 1 - x1, y2)
    elif transform_type == "flip_v":
        return (x1, 1 - y2, x2, 1 - y1)
    elif transform_type == "rotate_90":
        return (y1, 1 - x2, y2, 1 - x1)
    elif transform_type == "rotate_270":
        return (1 - y2, x1, 1 - y1, x2)
    return (x1, y1, x2, y2)


def class_name_to_material(name: str) -> str:
    """Map any dataset class name to a SortSage material category."""
    n = name.lower()
    # HrutikAdsare waste-detection-yolov8 classes
    if n in ("plastic",):
        return "plastic"
    if n in ("metal",):
        return "metal"
    if n in ("glass",):
        return "glass"
    if n in ("organic",):
        return "organic"
    if n in ("paper", "cardboard"):
        return "paper"
    if n in ("e-waste", "e_waste", "ewaste", "electronic", "battery"):
        return "e_waste"
    if n in ("medical", "hazard", "hazardous"):
        return "hazardous"
    # RealWaste Vietnamese classes
    if n in ("nhua_nilon", "nhua"):
        return "plastic"
    if n in ("kim_loai",):
        return "metal"
    if n in ("giay",):
        return "paper"
    if n in ("kho", "organic", "vegetation", "food", "food_organics"):
        return "organic"
    if n in ("glass",):
        return "glass"
    if n in ("textile", "textiles", "fabric", "clothing"):
        return "textile"
    if n in ("khac", "misc", "miscellaneous", "other", "waste"):
        return "unknown"
    # English fallbacks
    if "plastic" in n:
        return "plastic"
    if "metal" in n or "can" in n:
        return "metal"
    if "glass" in n:
        return "glass"
    if "cardboard" in n or "paper" in n:
        return "paper"
    if "organic" in n or "vegetation" in n or "food" in n:
        return "organic"
    if "textile" in n or "fabric" in n or "clothing" in n:
        return "textile"
    if "e-waste" in n or "ewaste" in n or "electronic" in n or "battery" in n:
        return "e_waste"
    if "hazard" in n:
        return "hazardous"
    return "unknown"


def _iou(box_a, box_b) -> float:
    """IoU of two boxes in xyxy pixel coords."""
    x1 = max(box_a[0], box_b[0])
    y1 = max(box_a[1], box_b[1])
    x2 = min(box_a[2], box_b[2])
    y2 = min(box_a[3], box_b[3])
    inter = max(0, x2 - x1) * max(0, y2 - y1)
    area_a = (box_a[2] - box_a[0]) * (box_a[3] - box_a[1])
    area_b = (box_b[2] - box_b[0]) * (box_b[3] - box_b[1])
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


def _nms(dets: list[dict], iou_thresh: float = 0.45) -> list[dict]:
    """Simple greedy NMS over detections."""
    dets = sorted(dets, key=lambda d: d["confidence"], reverse=True)
    keep: list[dict] = []
    for d in dets:
        if all(_iou(d["bbox_xyxy"], k["bbox_xyxy"]) < iou_thresh for k in keep):
            keep.append(d)
    return keep


class ONNXMaterialClassifier:
    def __init__(
        self,
        model_path: str = "models/waste_yolov8.onnx",
        confidence_thresholds: dict = None,
    ):
        self.model_path = model_path
        self.session = None
        self.input_name = None
        self.output_name = None
        self.class_names: list[str] = []
        self.imgsz = 640
        # Per-class confidence thresholds (tuned from validation)
        self.confidence_thresholds = confidence_thresholds or {
            "plastic": 0.30,
            "metal": 0.35,
            "organic": 0.30,
            "glass": 0.40,
            "paper": 0.35,
            "e_waste": 0.30,
            "hazardous": 0.30,
            "textile": 0.30,
            "default": 0.25,
        }
        self._load_model()

    def _load_model(self):
        try:
            import onnxruntime as ort

            # Use absolute path if possible or ensure we are relative to model file
            self.session = ort.InferenceSession(
                self.model_path, providers=["CPUExecutionProvider"]
            )
            self.input_name = self.session.get_inputs()[0].name
            self.output_name = self.session.get_outputs()[0].name

            # FIXED: Try both 'custom_metadata_map' (correct) and 'custom_data_map'
            model_meta = self.session.get_modelmeta()
            meta = {}
            if hasattr(model_meta, "custom_metadata_map"):
                meta = model_meta.custom_metadata_map
            elif hasattr(model_meta, "custom_data_map"):
                meta = model_meta.custom_data_map

            if "names" in meta:
                import ast

                parsed = ast.literal_eval(meta["names"])
                if isinstance(parsed, dict):
                    self.class_names = [parsed[i] for i in sorted(parsed.keys())]
                else:
                    self.class_names = list(parsed)

            # Fallback if names weren't in metadata
            if not self.class_names:
                # These are the default RealWaste classes in order
                self.class_names = [
                    "Cardboard",
                    "Food Organics",
                    "Glass",
                    "Metal",
                    "Miscellaneous",
                    "Paper",
                    "Plastic",
                    "Textiles",
                    "Vegetation",
                ]

            if "imgsz" in meta:
                import ast

                sz = ast.literal_eval(meta["imgsz"])
                self.imgsz = int(sz[0]) if isinstance(sz, (list, tuple)) else int(sz)

            logger.info(
                f"Loaded {self.model_path} | {len(self.class_names)} classes: "
                f"{self.class_names}"
            )
        except Exception as e:
            logger.warning(f"Could not load ONNX model from {self.model_path}: {e}")
            self.session = None

    def _preprocess(self, image) -> np.ndarray:
        image = image.resize((self.imgsz, self.imgsz))
        arr = np.array(image).astype(np.float32) / 255.0
        arr = np.transpose(arr, (2, 0, 1))  # HWC -> CHW
        arr = np.expand_dims(arr, axis=0)  # add batch dim
        return np.ascontiguousarray(arr)

    def _postprocess(self, output: np.ndarray, conf_thresh: float = 0.05) -> list[dict]:
        # YOLOv8 raw output: (1, 4+num_classes, 8400) -> transpose to (8400, 4+num_classes)
        preds = output[0].T
        boxes_cxcywh = preds[:, :4]
        scores_all = preds[:, 4:]

        class_ids = scores_all.argmax(axis=1)
        class_scores = scores_all.max(axis=1)
        mask = class_scores >= conf_thresh
        if not mask.any():
            return []

        boxes_cxcywh = boxes_cxcywh[mask]
        class_ids = class_ids[mask]
        class_scores = class_scores[mask]

        size = float(self.imgsz)
        dets = []
        for (xc, yc, w, h), cid, score in zip(boxes_cxcywh, class_ids, class_scores):
            x1, y1 = (xc - w / 2) / size, (yc - h / 2) / size
            x2, y2 = (xc + w / 2) / size, (yc + h / 2) / size
            name = (
                self.class_names[cid]
                if 0 <= cid < len(self.class_names)
                else f"class_{cid}"
            )
            material = class_name_to_material(name)
            dets.append(
                {
                    "bbox_xyxy": (x1, y1, x2, y2),
                    "bbox_norm": [
                        round(x1, 4),
                        round(y1, 4),
                        round(x2, 4),
                        round(y2, 4),
                    ],
                    "confidence": round(float(score), 4),
                    "class_id": int(cid),
                    "class_name": name,
                    "material": material,
                }
            )
        return _nms(dets)

    def classify(self, image) -> tuple[str, float]:
        """Main interface for the backend: returns (material, confidence)."""
        if self.session is None:
            return self._fallback_classify(image)
        try:
            outputs = self.session.run(
                [self.output_name], {self.input_name: self._preprocess(image)}
            )
            dets = self._postprocess(outputs[0])
            if not dets:
                return "unknown", 0.0
            top = dets[0]

            # Apply per-class confidence threshold
            material = top["material"]
            confidence = top["confidence"]
            threshold = self.confidence_thresholds.get(
                material, self.confidence_thresholds["default"]
            )
            if confidence < threshold:
                return "unknown", confidence
            return material, confidence
        except Exception as e:
            logger.error(f"YOLOv8 inference error: {e}")
            return self._fallback_classify(image)

    def classify_detailed(self, image) -> list[dict]:
        """All detections (post-NMS) for the advanced UI."""
        if self.session is None:
            return []
        try:
            outputs = self.session.run(
                [self.output_name], {self.input_name: self._preprocess(image)}
            )
            dets = self._postprocess(outputs[0])
            for d in dets:
                d.pop("bbox_xyxy", None)  # not JSON-serializable
            return dets
        except Exception as e:
            logger.error(f"YOLOv8 detailed inference error: {e}")
            return []

    def classify_with_tta(
        self, image, tta_transforms: list[str] | None = None
    ) -> tuple[str, float]:
        """Classify with Test-Time Augmentation for improved accuracy.

        Args:
            image: PIL Image to classify
            tta_transforms: List of transforms to apply. Default: ['original', 'flip_h', 'flip_v']

        Returns:
            Tuple of (material, confidence) with TTA-aggregated predictions
        """
        if tta_transforms is None:
            tta_transforms = ["original", "flip_h", "flip_v"]

        if self.session is None:
            return self._fallback_classify(image)

        all_dets = []
        for transform in tta_transforms:
            # Apply transform
            transformed_img = _apply_tta_transforms(image, transform)

            # Run inference
            try:
                outputs = self.session.run(
                    [self.output_name],
                    {self.input_name: self._preprocess(transformed_img)},
                )
                dets = self._postprocess(outputs[0])

                # Inverse transform bboxes
                for det in dets:
                    det["bbox_xyxy"] = _inverse_tta_bbox(
                        det["bbox_xyxy"], transform, self.imgsz
                    )
                    all_dets.append(det)
            except Exception as e:
                logger.error(f"TTA inference error for {transform}: {e}")
                continue

        if not all_dets:
            return "unknown", 0.0

        # Aggregate detections by material using NMS + confidence averaging
        # Group by material and find best detection per material
        material_best = {}
        for det in all_dets:
            mat = det["material"]
            conf = det["confidence"]
            if mat not in material_best or conf > material_best[mat]["confidence"]:
                material_best[mat] = det

        # Pick material with highest confidence
        best_mat = max(material_best.items(), key=lambda x: x[1]["confidence"])
        material = best_mat[0]
        confidence = best_mat[1]["confidence"]

        # Apply per-class confidence threshold
        threshold = self.confidence_thresholds.get(
            material, self.confidence_thresholds["default"]
        )
        if confidence < threshold:
            return "unknown", confidence
        return material, confidence

    def _fallback_classify(self, image) -> tuple[str, float]:
        """Color heuristic when the model file is missing."""
        gray = np.array(image.convert("L"))
        rgb = np.array(image.convert("RGB"))
        r, g, b = rgb[:, :, 0].mean(), rgb[:, :, 1].mean(), rgb[:, :, 2].mean()
        if gray.mean() > 180 and abs(r - g) < 20 and abs(g - b) < 20:
            return "metal", 0.65
        if g > r * 1.2 and g > b * 1.2:
            return "organic", 0.60
        return "plastic", 0.55


if __name__ == "__main__":
    from PIL import Image

    c = ONNXMaterialClassifier()
    img = Image.new("RGB", (640, 640), color=(200, 150, 100))
    print("classify():", c.classify(img))
    print("detailed():", c.classify_detailed(img))

#!/usr/bin/env python3
"""Download and export YOLOv8 waste detection model to ONNX.

Usage:
    python models/download_model.py
    # or from repo root:
    python backend/models/download_model.py

Downloads best.pt from HuggingFace (HrutikAdsare/waste-detection-yolov8),
exports to ONNX as models/best.onnx, and verifies the export.
"""

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent.parent
MODELS_DIR = REPO_ROOT / "backend" / "models"
MODEL_PT = MODELS_DIR / "best.pt"
MODEL_ONNX = MODELS_DIR / "best.onnx"
HF_REPO = "HrutikAdsare/waste-detection-yolov8"
HF_FILE = "best.pt"


def main():
    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Download .pt if missing
    if not MODEL_PT.exists():
        print(f"Downloading {HF_FILE} from {HF_REPO}...")
        try:
            from huggingface_hub import hf_hub_download

            hf_hub_download(
                repo_id=HF_REPO,
                filename=HF_FILE,
                local_dir=MODELS_DIR,
                local_dir_use_symlinks=False,
            )
            print(f"  Saved to {MODEL_PT}")
        except Exception as e:
            print(f"ERROR: Failed to download from HuggingFace: {e}")
            print(
                "       Ensure 'huggingface_hub' is installed and network is available."
            )
            return 1
    else:
        print(
            f"Model weights already present: {MODEL_PT} ({MODEL_PT.stat().st_size / 1e6:.1f} MB)"
        )

    # 2. Export to ONNX if missing or stale
    if not MODEL_ONNX.exists() or MODEL_ONNX.stat().st_mtime < MODEL_PT.stat().st_mtime:
        print("Exporting to ONNX...")
        try:
            from ultralytics import YOLO

            model = YOLO(str(MODEL_PT))
            # Export with class names in metadata (critical for ONNXMaterialClassifier)
            exported_path = model.export(
                format="onnx",
                imgsz=640,
                opset=12,
                simplify=True,
                dynamic=False,
            )
            # ultralytics saves alongside the .pt file
            exported_on = (
                Path(exported_path)
                if isinstance(exported_path, str)
                else Path(str(MODEL_PT).replace(".pt", ".onnx"))
            )
            if exported_on != MODEL_ONNX:
                # Move to canonical location if needed
                import shutil

                shutil.move(str(exported_on), str(MODEL_ONNX))
            print(
                f"  Exported to {MODEL_ONNX} ({MODEL_ONNX.stat().st_size / 1e6:.1f} MB)"
            )
        except Exception as e:
            print(f"ERROR: ONNX export failed: {e}")
            return 1
    else:
        print(
            f"ONNX model up to date: {MODEL_ONNX} ({MODEL_ONNX.stat().st_size / 1e6:.1f} MB)"
        )

    # 3. Quick verification
    print("Verifying ONNX model...")
    try:
        import numpy as np
        import onnxruntime as ort

        sess = ort.InferenceSession(str(MODEL_ONNX), providers=["CPUExecutionProvider"])
        inp = sess.get_inputs()[0]
        out = sess.get_outputs()[0]
        meta = sess.get_modelmeta()
        names_meta = getattr(meta, "custom_metadata_map", {}).get("names", "missing")
        print(f"  Input:  {inp.name} {inp.shape}")
        print(f"  Output: {out.name} {out.shape}")
        print(f"  Classes metadata: {names_meta}")

        # Dummy inference
        dummy = np.random.rand(1, 3, 640, 640).astype(np.float32)
        _ = sess.run([out.name], {inp.name: dummy})
        print("  Dummy inference: OK")
    except Exception as e:
        print(f"ERROR: Verification failed: {e}")
        return 1

    print("\n[OK] Model download/export complete and verified.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

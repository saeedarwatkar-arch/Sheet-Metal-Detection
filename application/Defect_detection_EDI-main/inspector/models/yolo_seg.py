"""YOLO11n NEU-DET steel surface defect detection plugin."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from inspector.config import NEU_DET_CLASSES, load_category_config, validate_category
from inspector.models.base import BaseModelPlugin, PredictionResult, ensure_rgb_uint8


class YoloSegPlugin(BaseModelPlugin):
    model_name = "yolo11n_neu_det"

    def __init__(self, artifact_path: Path | None = None, category: str = "NEU-DET"):
        validate_category(category)
        self.category = category
        self.artifact_path = artifact_path
        self.backend = "unloaded"
        self.load_error: str | None = None
        self.meta: dict[str, Any] = {}
        self._yolo: Any = None
        self.version: str = "yolo11n-neu-det"
        self.imgsz: int = 320
        self.conf: float = 0.25
        self.class_names: list[str] = list(NEU_DET_CLASSES)

        if artifact_path is not None and artifact_path.is_file():
            meta_path = artifact_path.parent / "metadata.json"
            if meta_path.is_file():
                try:
                    self.meta = json.loads(meta_path.read_text(encoding="utf-8"))
                except Exception:
                    self.meta = {}
            self.version = str(self.meta.get("version", "yolo11n-neu-det"))
            self.imgsz = int(self.meta.get("imgsz", 320))
            self.conf = float(self.meta.get("conf", 0.25))
            self._load(artifact_path)
        else:
            self.load_error = f"YOLO weights file not found: {artifact_path}"

    def _load(self, path: Path) -> None:
        ext = path.suffix.lower()
        if ext != ".pt":
            self.load_error = f"Unsupported YOLO artifact extension: {ext}"
            return
        try:
            from ultralytics import YOLO  # type: ignore

            self._yolo = YOLO(str(path))
            if getattr(self._yolo, "names", None):
                names_map = self._yolo.names
                if isinstance(names_map, dict):
                    self.class_names = [str(names_map[k]) for k in sorted(names_map.keys())]
                elif isinstance(names_map, (list, tuple)):
                    self.class_names = [str(n) for n in names_map]
            self.backend = "ultralytics"
        except Exception as exc:
            self.load_error = f"Failed to load YOLO weights {path.name}: {exc}"

    @property
    def is_loaded(self) -> bool:
        return self.backend == "ultralytics" and self._yolo is not None

    def predict(self, image: Image.Image | np.ndarray, category: str) -> PredictionResult:
        validate_category(category)
        cfg = load_category_config(category)
        t0 = time.perf_counter()

        if not self.is_loaded:
            return PredictionResult(
                score=0.0,
                anomaly_map=None,
                mask=None,
                metadata={
                    "model_name": self.model_name,
                    "version": self.version,
                    "category": category,
                    "backend": self.backend,
                    "loaded": False,
                    "status": "SKIPPED",
                    "boxes": [],
                    "classes": self.class_names,
                    "detail": self.load_error or "YOLO weights not loaded",
                },
            )

        rgb = ensure_rgb_uint8(image)
        orig_h, orig_w = rgb.shape[:2]
        conf_thr = float(cfg.yolo_conf_threshold or self.conf)

        # Reuse exact inference configuration from NEU-DET-Project/app.py
        pil_img = Image.fromarray(rgb)
        res = self._yolo.predict(
            source=pil_img,
            imgsz=self.imgsz,
            conf=conf_thr,
            device="cpu",
            verbose=False,
        )[0]

        # Ultralytics result.plot() returns BGR uint8; convert to RGB for PIL saving.
        plotted_bgr = res.plot()
        annotated_rgb = np.asarray(plotted_bgr[:, :, ::-1], dtype=np.uint8)

        union_mask = np.zeros((orig_h, orig_w), dtype=np.uint8)
        boxes_out: list[dict[str, Any]] = []
        max_conf = 0.0

        if res.boxes is not None and len(res.boxes) > 0:
            confs = res.boxes.conf.cpu().numpy()
            clss = res.boxes.cls.cpu().numpy()
            xyxyn = res.boxes.xyxyn.cpu().numpy()
            xyxy = res.boxes.xyxy.cpu().numpy()

            names = getattr(self._yolo, "names", {})
            for c, cls_id, bn, bp in zip(confs, clss, xyxyn, xyxy):
                cf = float(c)
                cid = int(cls_id)
                cls_name = (
                    str(names[cid])
                    if isinstance(names, dict) and cid in names
                    else (
                        str(names[cid])
                        if isinstance(names, (list, tuple)) and 0 <= cid < len(names)
                        else f"class_{cid}"
                    )
                )
                max_conf = max(max_conf, cf)
                x1n, y1n, x2n, y2n = [float(v) for v in bn]
                px1, py1, px2, py2 = [round(float(v), 1) for v in bp]
                boxes_out.append(
                    {
                        "defect_class": cls_name,
                        "confidence": round(cf, 4),
                        "bbox": {
                            "x": round(x1n, 6),
                            "y": round(y1n, 6),
                            "w": round(max(0.0, x2n - x1n), 6),
                            "h": round(max(0.0, y2n - y1n), 6),
                        },
                        "bbox_px": [px1, py1, px2, py2],
                    }
                )
                ix1 = max(0, min(orig_w, int(round(px1))))
                iy1 = max(0, min(orig_h, int(round(py1))))
                ix2 = max(0, min(orig_w, int(round(px2))))
                iy2 = max(0, min(orig_h, int(round(py2))))
                if ix2 > ix1 and iy2 > iy1:
                    union_mask[iy1:iy2, ix1:ix2] = 1

        # Sort highest-confidence detection first
        boxes_out.sort(key=lambda b: b["confidence"], reverse=True)
        mask_area_frac = float(np.count_nonzero(union_mask)) / float(max(1, orig_h * orig_w))
        latency_ms = (time.perf_counter() - t0) * 1000.0

        return PredictionResult(
            score=max_conf,
            anomaly_map=None,
            mask=union_mask,
            metadata={
                "model_name": self.model_name,
                "version": self.version,
                "category": category,
                "backend": self.backend,
                "loaded": True,
                "boxes": boxes_out,
                "classes": self.class_names,
                "imgsz": self.imgsz,
                "conf_threshold": conf_thr,
                "mask_area_frac": round(mask_area_frac, 6),
                "latency_ms": round(latency_ms, 2),
                "annotated_image": annotated_rgb,
                "detail": f"Detected {len(boxes_out)} defect(s)" if boxes_out else "No defects detected",
            },
        )

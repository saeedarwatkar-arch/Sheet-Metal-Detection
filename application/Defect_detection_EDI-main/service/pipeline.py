"""End-to-end NEU-DET YOLO11n inspection pipeline orchestrator and artifact saver."""

from __future__ import annotations

import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from inspector.config import CATEGORIES, load_category_config, validate_category
from inspector.fusion import FusionInput, evaluate_rule_fusion
from inspector.models import ModelRegistry
from service.db import STORAGE_DIR


def _save_inspection_images(
    rgb: Image.Image,
    out_dir: Path,
    annotated_rgb: np.ndarray | None,
    yolo_mask: np.ndarray | None,
) -> dict[str, str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    orig_path = out_dir / "original.png"
    rgb.save(orig_path)

    mask_rel = ""
    if yolo_mask is not None and np.any(yolo_mask > 0):
        m_path = out_dir / "mask.png"
        Image.fromarray((yolo_mask > 0).astype(np.uint8) * 255).save(m_path)
        mask_rel = m_path.relative_to(STORAGE_DIR).as_posix()

    ov_path = out_dir / "overlay.png"
    if annotated_rgb is not None:
        Image.fromarray(annotated_rgb).save(ov_path)
    else:
        rgb.save(ov_path)

    return {
        "image_rel_path": orig_path.relative_to(STORAGE_DIR).as_posix(),
        "heatmap_rel_path": "",
        "mask_rel_path": mask_rel,
        "overlay_rel_path": ov_path.relative_to(STORAGE_DIR).as_posix(),
    }


class InspectionEngine:
    """Holds singleton ModelRegistry loaded once at FastAPI startup."""

    def __init__(self) -> None:
        self.registry = ModelRegistry()

    def reload_models(self) -> None:
        self.registry.reload()

    def run_inspection(
        self,
        image: Image.Image,
        category: str = "NEU-DET",
        camera: str = "Web Upload",
        operator: str = "Inspector",
        batch_id: str = "LIVE-001",
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        category = validate_category(category)
        cfg = load_category_config(category)
        rgb = image.convert("RGB")

        # Run NEU-DET YOLO11n detection
        yolo_plugin = self.registry.get_yolo_plugin(category)
        yolo_res = yolo_plugin.predict(rgb, category)
        annotated_rgb = yolo_res.metadata.pop("annotated_image", None)

        # Evaluate verdict directly from YOLO detections
        fusion = evaluate_rule_fusion(FusionInput(category=category, yolo=yolo_res))

        inspection_id = (
            f"INS-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}-"
            f"{uuid.uuid4().hex[:6].upper()}"
        )
        out_dir = STORAGE_DIR / "inspections" / inspection_id
        paths = _save_inspection_images(
            rgb=rgb,
            out_dir=out_dir,
            annotated_rgb=annotated_rgb,
            yolo_mask=yolo_res.mask,
        )

        total_ms = (time.perf_counter() - t0) * 1000.0
        model_versions = {
            "yolo": f"{yolo_res.metadata.get('model_name', 'yolo11n_neu_det')}:{yolo_res.metadata.get('version', 'yolo11n-neu-det')}",
        }
        thresholds = {
            "yolo_conf_threshold": float(cfg.yolo_conf_threshold),
        }
        branch_outputs = {
            "geometry": {
                "status": "SKIPPED",
                "applicable": False,
                "score": 0.0,
                "features": {},
                "checks": [],
                "failed_regions": [],
                "calibrated": False,
                "latency_ms": 0.0,
            },
            "anomaly": {
                "status": "SKIPPED",
                "loaded": False,
                "model_name": "none",
                "backend": "disabled",
                "score": 0.0,
                "threshold": 0.5,
                "amap_peak": 0.0,
                "amap_area": 0.0,
                "detail": "Inactive — NEU-DET YOLO11n object detection active.",
                "latency_ms": 0.0,
            },
            "yolo": {
                "status": fusion.branch_statuses["yolo"],
                "loaded": bool(yolo_res.metadata.get("loaded", False)),
                "backend": str(yolo_res.metadata.get("backend", "unloaded")),
                "score": round(float(yolo_res.score), 4),
                "mask_area_frac": float(yolo_res.metadata.get("mask_area_frac", 0.0)),
                "boxes": yolo_res.metadata.get("boxes", []),
                "classes": yolo_res.metadata.get("classes", []),
                "detail": str(yolo_res.metadata.get("detail", "")),
                "latency_ms": float(yolo_res.metadata.get("latency_ms", 0.0)),
            },
            "fusion": {
                "verdict": fusion.verdict,
                "score": fusion.score,
                "reason_codes": fusion.reason_codes,
                "explanation": fusion.explanation,
                "branch_statuses": fusion.branch_statuses,
                "normalized_features": fusion.normalized_features,
            },
        }

        confidence = round(float(yolo_res.score), 4) if yolo_res.metadata.get("boxes") else 1.0

        return {
            "id": inspection_id,
            "category": category,
            "kind": CATEGORIES[category]["kind"],
            "camera": camera,
            "operator": operator,
            "batch_id": batch_id,
            "verdict": fusion.verdict,
            "ai_verdict": fusion.verdict,
            "score": fusion.score,
            "confidence": confidence,
            "latency_ms": round(total_ms, 2),
            "reason_codes": fusion.reason_codes,
            "explanation": fusion.explanation,
            "model_versions": model_versions,
            "thresholds": thresholds,
            "branch_outputs": branch_outputs,
            "paths": paths,
        }

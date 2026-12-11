"""Rule-based verdict evaluation for NEU-DET YOLO11n defect detection."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from inspector.config import load_category_config, validate_category
from inspector.models.base import PredictionResult

Verdict = Literal["NORMAL", "ANOMALOUS", "REVIEW"]


@dataclass
class FusionInput:
    category: str
    anomaly: PredictionResult | None = None
    yolo: PredictionResult | None = None
    geometry: PredictionResult | None = None


@dataclass
class FusionOutput:
    verdict: Verdict
    score: float
    reason_codes: list[str]
    explanation: str
    branch_statuses: dict[str, str]
    normalized_features: dict[str, float] = field(default_factory=dict)


def evaluate_rule_fusion(inp: FusionInput) -> FusionOutput:
    """Derive inspection verdict directly from loaded YOLO11n detections."""
    category = validate_category(inp.category)
    cfg = load_category_config(category)

    branch_statuses: dict[str, str] = {"geometry": "SKIPPED", "anomaly": "SKIPPED", "yolo": "SKIPPED"}
    reason_codes: list[str] = []

    yolo_loaded = bool(inp.yolo and inp.yolo.metadata.get("loaded", False))
    boxes: list[dict[str, Any]] = list(inp.yolo.metadata.get("boxes", [])) if (inp.yolo and yolo_loaded) else []
    yolo_conf = float(inp.yolo.score) if (inp.yolo and yolo_loaded) else 0.0
    yolo_area = float(inp.yolo.metadata.get("mask_area_frac", 0.0)) if (inp.yolo and yolo_loaded) else 0.0

    if not yolo_loaded:
        verdict: Verdict = "REVIEW"
        reason_codes.append("MODEL_AWAITING_WEIGHTS")
        explanation = f"REVIEW ({category}): YOLO11n weights not loaded."
    elif len(boxes) > 0:
        branch_statuses["yolo"] = "FAIL"
        verdict = "ANOMALOUS"
        reason_codes.append("DEFECT_DETECTED")
        summary = ", ".join(
            f"{b['defect_class']} ({b['confidence'] * 100:.1f}%)" for b in boxes[:5]
        )
        if len(boxes) > 5:
            summary += f", +{len(boxes) - 5} more"
        explanation = f"ANOMALOUS ({category}): detected {len(boxes)} defect(s) — {summary}."
    else:
        branch_statuses["yolo"] = "PASS"
        verdict = "NORMAL"
        reason_codes.append("ALL_CHECKS_NORMAL")
        explanation = (
            f"NORMAL ({category}): no defects detected above confidence threshold "
            f"{cfg.yolo_conf_threshold:.2f}."
        )

    return FusionOutput(
        verdict=verdict,
        score=round(yolo_conf, 4),
        reason_codes=reason_codes,
        explanation=explanation,
        branch_statuses=branch_statuses,
        normalized_features={
            "yolo_conf": round(yolo_conf, 4),
            "yolo_area": round(yolo_area, 6),
            "defect_count": float(len(boxes)),
        },
    )

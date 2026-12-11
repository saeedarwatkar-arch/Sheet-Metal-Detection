"""YAML configuration loader and category metadata for Shield Sight NEU-DET Inspection."""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

ROOT_DIR = Path(__file__).resolve().parent.parent
WORKSPACE_ROOT = ROOT_DIR.parent
CONFIGS_DIR = ROOT_DIR / "configs"
MODELS_DIR = ROOT_DIR / "models"
ARTIFACTS_DIR = ROOT_DIR / "artifacts"
DATA_DIR = ROOT_DIR / "data"


def _resolve_neu_det_project_dir() -> Path:
    env_override = os.environ.get("NEU_DET_PROJECT_DIR")
    if env_override:
        return Path(env_override)
    candidates = [
        # Restructured layout: Sheet-Metal-Detection/application/Defect_detection_EDI-main -> Sheet-Metal-Detection/model/NEU-DET-Project
        ROOT_DIR.parent.parent / "model" / "NEU-DET-Project",
        # Legacy flat layout: EDI_ESE/Defect_detection_EDI-main -> EDI_ESE/NEU-DET-Project
        ROOT_DIR.parent / "NEU-DET-Project",
    ]
    for cand in candidates:
        if cand.is_dir():
            return cand
    return candidates[0]


NEU_DET_PROJECT_DIR = _resolve_neu_det_project_dir()
NEU_DET_DATASET_DIR = NEU_DET_PROJECT_DIR / "NEU-DET-YOLO"
NEU_DET_WEIGHTS_PATH = NEU_DET_PROJECT_DIR / "runs" / "yolo11n_neu_det" / "weights" / "best.pt"

NEU_DET_CLASSES = [
    "crazing",
    "inclusion",
    "patches",
    "pitted_surface",
    "rolled-in_scale",
    "scratches",
]

CATEGORIES: dict[str, dict[str, Any]] = {
    "NEU-DET": {
        "kind": "texture",
        "display_name": "NEU-DET Steel Surface",
        "has_fg_mask": False,
        "geometry_enabled": False,
        "native_resolution": [200, 200],
    },
}


def validate_category(category: str) -> str:
    if category not in CATEGORIES:
        raise ValueError(
            f"Unknown category '{category}'. Valid categories: {sorted(CATEGORIES.keys())}"
        )
    return category


def is_casting_category(category: str) -> bool:
    validate_category(category)
    return bool(CATEGORIES[category]["geometry_enabled"])


def load_yaml(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    return data if isinstance(data, dict) else {}


def config_hash(data: dict[str, Any]) -> str:
    encoded = json.dumps(data, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()[:16]


@dataclass
class CategoryConfig:
    category: str
    kind: str
    geometry_enabled: bool
    anomaly_model: str = "yolo"
    input_size: tuple[int, int] = (320, 320)
    anomaly_threshold: float = 0.50
    review_margin: float = 0.05
    yolo_conf_threshold: float = 0.25
    yolo_mask_area_threshold: float = 0.0
    fusion_mode: str = "rules"
    raw: dict[str, Any] = field(default_factory=dict)


def load_category_config(
    category: str,
    configs_dir: Path = CONFIGS_DIR,
) -> CategoryConfig:
    validate_category(category)
    meta = CATEGORIES[category]
    defaults = load_yaml(configs_dir / "defaults.yaml")
    models_cfg = load_yaml(configs_dir / "models.yaml")
    cat_cfg = load_yaml(configs_dir / "categories" / f"{category}.yaml")
    fusion_cfg = load_yaml(configs_dir / "fusion" / f"{category}.yaml")

    merged: dict[str, Any] = {}
    merged.update(defaults)
    merged.update(cat_cfg)
    if fusion_cfg:
        merged["fusion"] = fusion_cfg

    prod_model = (
        models_cfg.get("production", {}).get(category, {}).get("model")
        or merged.get("anomaly_model")
        or "yolo"
    )
    raw_size = merged.get("input_size", [320, 320])
    input_size = (int(raw_size[0]), int(raw_size[1]))

    thresholds = merged.get("thresholds", {})
    fusion_section = merged.get("fusion", {})

    return CategoryConfig(
        category=category,
        kind=str(meta["kind"]),
        geometry_enabled=bool(meta["geometry_enabled"]),
        anomaly_model=str(prod_model),
        input_size=input_size,
        anomaly_threshold=float(thresholds.get("anomaly_score", 0.50)),
        review_margin=float(thresholds.get("review_margin", 0.05)),
        yolo_conf_threshold=float(thresholds.get("yolo_conf", 0.25)),
        yolo_mask_area_threshold=float(thresholds.get("yolo_mask_area_frac", 0.0)),
        fusion_mode=str(fusion_section.get("mode", "rules")),
        raw=merged,
    )

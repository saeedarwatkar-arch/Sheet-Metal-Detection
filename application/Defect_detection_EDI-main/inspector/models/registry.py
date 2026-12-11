"""Model Registry resolving trained NEU-DET YOLO11n weights (`best.pt`)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from inspector.config import (
    ARTIFACTS_DIR,
    CATEGORIES,
    MODELS_DIR,
    NEU_DET_WEIGHTS_PATH,
    load_category_config,
    validate_category,
)
from inspector.models.base import BaseModelPlugin
from inspector.models.yolo_seg import YoloSegPlugin

ALL_MODEL_TYPES = ("yolo_seg",)
WEIGHT_EXTS = (".pt", ".onnx", ".ckpt", ".pth")


@dataclass
class RegisteredModelInfo:
    model_type: str
    category: str
    artifact_path: Path | None
    loaded: bool
    backend: str
    version: str
    threshold: float
    detail: str
    metadata: dict[str, Any] = field(default_factory=dict)


class ModelRegistry:
    """Loads exported YOLO model artifacts once and exposes reload() for hot updates."""

    def __init__(
        self,
        models_dir: Path = MODELS_DIR,
        artifacts_dir: Path = ARTIFACTS_DIR,
    ):
        self.models_dir = models_dir
        self.artifacts_dir = artifacts_dir
        self.models_dir.mkdir(parents=True, exist_ok=True)
        self.artifacts_dir.mkdir(parents=True, exist_ok=True)
        self._plugins: dict[tuple[str, str], BaseModelPlugin] = {}
        self._infos: dict[tuple[str, str], RegisteredModelInfo] = {}
        self.reload()

    def _find_artifact(self, model_type: str, category: str) -> Path | None:
        search_roots = [self.models_dir, self.artifacts_dir]
        aliases = [model_type, "yolo", "yolo11", "yolo11n"]

        for root in search_roots:
            if not root.is_dir():
                continue
            for alias in aliases:
                cat_dir = root / alias / category
                if cat_dir.is_dir():
                    for ext in WEIGHT_EXTS:
                        for name in (f"best{ext}", f"model{ext}", f"weights{ext}"):
                            p = cat_dir / name
                            if p.is_file():
                                return p
                    for p in sorted(cat_dir.iterdir()):
                        if p.is_file() and p.suffix.lower() in WEIGHT_EXTS:
                            return p

            for alias in aliases:
                for sep in ("_", "-"):
                    for ext in WEIGHT_EXTS:
                        p = root / f"{alias}{sep}{category}{ext}"
                        if p.is_file():
                            return p

        # Fallback to trained NEU-DET YOLO11n best.pt weights
        if NEU_DET_WEIGHTS_PATH.is_file():
            return NEU_DET_WEIGHTS_PATH
        return None

    def reload(self) -> None:
        self._plugins.clear()
        self._infos.clear()

        for target in CATEGORIES.keys():
            path = self._find_artifact("yolo_seg", target)
            plugin = YoloSegPlugin(artifact_path=path, category=target)
            self._plugins[("yolo_seg", target)] = plugin

            meta: dict[str, Any] = {}
            if path is not None and (path.parent / "metadata.json").is_file():
                try:
                    meta = json.loads((path.parent / "metadata.json").read_text(encoding="utf-8"))
                except Exception:
                    meta = {}

            cfg = load_category_config(target)
            detail = (
                plugin.load_error
                or (f"Loaded {path.name} ({len(plugin.class_names)} classes)" if plugin.is_loaded and path else "Awaiting YOLO best.pt weights")
            )
            self._infos[("yolo_seg", target)] = RegisteredModelInfo(
                model_type="yolo11n",
                category=target,
                artifact_path=path,
                loaded=plugin.is_loaded,
                backend=plugin.backend,
                version=plugin.version,
                threshold=cfg.yolo_conf_threshold,
                detail=detail,
                metadata=meta,
            )

    def get_yolo_plugin(self, category: str) -> YoloSegPlugin:
        validate_category(category)
        p = self._plugins.get(("yolo_seg", category))
        if isinstance(p, YoloSegPlugin):
            return p
        return YoloSegPlugin(artifact_path=None, category=category)

    def list_models(self) -> list[RegisteredModelInfo]:
        return list(self._infos.values())

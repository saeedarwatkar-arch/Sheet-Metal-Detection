"""Model plugins and registry for NEU-DET YOLO11n inspection."""

from .base import BaseModelPlugin, PredictionResult
from .registry import ModelRegistry, RegisteredModelInfo
from .yolo_seg import YoloSegPlugin

__all__ = [
    "BaseModelPlugin",
    "ModelRegistry",
    "PredictionResult",
    "RegisteredModelInfo",
    "YoloSegPlugin",
]

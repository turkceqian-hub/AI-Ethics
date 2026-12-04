"""Local PyTorch model inference supporting both v1 (MobileNetV2) and v2 (EfficientNet-B0) models."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageOps

try:
    import torch
    import torch.nn as nn
    from torchvision import models, transforms

    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False

IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]


@dataclass
class HealthPrediction:
    """Leaf health preliminary screening result."""

    label: str  # "healthy" | "abnormal" | "unavailable"
    label_zh: str
    confidence: float
    method: str  # "local_cnn" | "color_heuristic_fallback"
    detail: str


class LocalPlantPredictor:
    """Loads local PyTorch checkpoints for fully offline inference (auto-prefers v2 over v1)."""

    def __init__(self, models_dir: Path) -> None:
        self.models_dir = models_dir
        self.species_v2_ckpt = models_dir / "species_efficientnet_b0_v2.pth"
        self.species_v1_ckpt = models_dir / "species_mobilenetv2.pth"
        self.health_ckpt = models_dir / "health_mobilenetv2.pth"

        self.device = (
            torch.device("cuda" if (TORCH_AVAILABLE and torch.cuda.is_available()) else "cpu")
            if TORCH_AVAILABLE
            else None
        )
        self.species_model = None
        self.species_classes: list[str] = []
        self.species_model_label: str = "未載入"
        self.species_version: str = "none"
        self.health_model = None
        self.health_classes: list[str] = []

        if TORCH_AVAILABLE:
            self._eval_tf = transforms.Compose(
                [
                    transforms.Resize(256),
                    transforms.CenterCrop(224),
                    transforms.ToTensor(),
                    transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
                ]
            )
            self._load_models()

    @property
    def has_species_model(self) -> bool:
        return self.species_model is not None

    @property
    def has_health_model(self) -> bool:
        return self.health_model is not None

    @staticmethod
    def _build_backbone(arch: str, num_classes: int, dropout: float = 0.3) -> "nn.Module":
        if arch == "efficientnet_b0":
            model = models.efficientnet_b0(weights=None)
            in_features = model.classifier[1].in_features
            model.classifier = nn.Sequential(
                nn.Dropout(p=dropout),
                nn.Linear(in_features, num_classes),
            )
            return model
        # Default: mobilenet_v2
        model = models.mobilenet_v2(weights=None)
        in_features = model.classifier[1].in_features
        model.classifier = nn.Sequential(
            nn.Dropout(p=dropout),
            nn.Linear(in_features, num_classes),
        )
        return model

    def _load_models(self) -> None:
        # Auto-select v2 EfficientNet-B0 if available, else v1 MobileNetV2
        chosen_ckpt = None
        if self.species_v2_ckpt.exists():
            chosen_ckpt = self.species_v2_ckpt
            self.species_version = "v2"
        elif self.species_v1_ckpt.exists():
            chosen_ckpt = self.species_v1_ckpt
            self.species_version = "v1"

        if chosen_ckpt is not None:
            ckpt = torch.load(chosen_ckpt, map_location=self.device, weights_only=False)
            arch = ckpt.get("arch", "mobilenet_v2")
            dropout = float(ckpt.get("dropout", 0.3))
            self.species_classes = ckpt["class_names"]
            model = self._build_backbone(arch, len(self.species_classes), dropout=dropout)
            model.load_state_dict(ckpt["state_dict"])
            self.species_model = model.to(self.device).eval()
            self.species_model_label = f"{arch} ({self.species_version})"

        if self.health_ckpt.exists():
            ckpt = torch.load(self.health_ckpt, map_location=self.device, weights_only=False)
            arch = ckpt.get("arch", "mobilenet_v2")
            self.health_classes = ckpt.get("class_names", ["abnormal", "healthy"])
            model = self._build_backbone(arch, len(self.health_classes), dropout=0.3)
            model.load_state_dict(ckpt["state_dict"])
            self.health_model = model.to(self.device).eval()

    def predict_species(self, image: Image.Image, top_k: int = 3, use_tta: bool = True) -> list[dict[str, Any]]:
        """Return Top-K species predictions (with light 2-view TTA for higher field stability)."""
        if not self.has_species_model:
            return []

        rgb = image.convert("RGB")
        views = [self._eval_tf(rgb)]
        if use_tta:
            views.append(self._eval_tf(ImageOps.mirror(rgb)))
        batch = torch.stack(views, dim=0).to(self.device)

        with torch.no_grad():
            probs = torch.softmax(self.species_model(batch), dim=1).mean(dim=0).cpu().numpy()

        top_indices = np.argsort(probs)[::-1][:top_k]
        return [
            {
                "species_id": self.species_classes[idx],
                "confidence": float(probs[idx]),
            }
            for idx in top_indices
        ]

    def predict_health(self, image: Image.Image) -> HealthPrediction:
        """Predict leaf health via local CNN if available, else via transparent color heuristic."""
        if self.has_health_model:
            tensor = self._eval_tf(image.convert("RGB")).unsqueeze(0).to(self.device)
            with torch.no_grad():
                probs = torch.softmax(self.health_model(tensor), dim=1).squeeze(0).cpu().numpy()
            pred_idx = int(np.argmax(probs))
            pred_label = self.health_classes[pred_idx]
            conf = float(probs[pred_idx])
            if pred_label == "healthy":
                return HealthPrediction(
                    label="healthy",
                    label_zh="外觀大致健康（未見明顯病斑）",
                    confidence=conf,
                    method="local_cnn",
                    detail="由本地葉片健康二分類模型（MobileNetV2）推論，僅供外觀初檢參考。",
                )
            return HealthPrediction(
                label="abnormal",
                label_zh="偵測到葉片異常跡象（可能枯黃、斑點或病蟲害）",
                confidence=conf,
                method="local_cnn",
                detail="由本地葉片健康二分類模型（MobileNetV2）偵測到異常視覺特徵，建議進一步以專業資料或農業改良場確認。",
            )

        return self._color_heuristic_health(image)

    @staticmethod
    def _color_heuristic_health(image: Image.Image) -> HealthPrediction:
        """Simple transparent HSV color-ratio fallback when health_mobilenetv2.pth is not yet placed."""
        small = image.convert("RGB").resize((160, 160))
        hsv = np.array(small.convert("HSV"), dtype=np.float32)
        h = hsv[:, :, 0] * (360.0 / 255.0)
        s = hsv[:, :, 1] / 255.0
        v = hsv[:, :, 2] / 255.0

        green_mask = (h >= 65) & (h <= 165) & (s >= 0.20) & (v >= 0.15)
        yellow_brown_mask = (h >= 15) & (h < 65) & (s >= 0.25) & (v >= 0.15) & (v <= 0.90)

        green_px = int(green_mask.sum())
        abnormal_px = int(yellow_brown_mask.sum())
        foliage_px = green_px + abnormal_px

        if foliage_px < 400:
            return HealthPrediction(
                label="unavailable",
                label_zh="葉片像素不足，無法以基礎色彩評估健康",
                confidence=0.0,
                method="color_heuristic_fallback",
                detail="未載入本地葉片健康 CNN，且照片中綠色葉面比例過低（可能以花朵或樹幹為主）。",
            )

        abnormal_ratio = abnormal_px / foliage_px
        if abnormal_ratio >= 0.28:
            conf = min(0.85, 0.50 + abnormal_ratio * 0.5)
            return HealthPrediction(
                label="abnormal",
                label_zh="基礎外觀觀察：葉面出現較明顯枯黃或褐斑色塊",
                confidence=float(conf),
                method="color_heuristic_fallback",
                detail=f"未載入健康 CNN，改用備援色彩分析：葉面枯黃／褐斑像素佔比約 {abnormal_ratio:.0%}。",
            )
        conf = min(0.85, 0.85 - abnormal_ratio)
        return HealthPrediction(
            label="healthy",
            label_zh="基礎外觀觀察：葉片以健康翠綠色為主",
            confidence=float(conf),
            method="color_heuristic_fallback",
            detail=f"未載入健康 CNN，改用備援色彩分析：葉面枯黃／褐斑色塊佔比低（約 {abnormal_ratio:.0%}）。",
        )

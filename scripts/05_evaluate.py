"""Evaluate the trained species classifier on the held-out 15% test set.

Generates all metrics required by the proposal:
- Accuracy, Top-3 Accuracy, Macro Precision / Recall / F1-Score
- Toxic species dedicated Recall (Alocasia odora / Urtica thunbergiana)
- High-res Confusion Matrix PNG
- Error Analysis Grid PNG (visualizing all misclassified test samples)

Usage:
    python scripts/05_evaluate.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn as nn
from PIL import Image
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from torch.utils.data import DataLoader
from torchvision import datasets, models, transforms

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SPLIT_DIR = PROJECT_ROOT / "data" / "split"
PLANTS_JSON = PROJECT_ROOT / "data" / "plants.json"
MODELS_DIR = PROJECT_ROOT / "models"
REPORTS_DIR = PROJECT_ROOT / "reports"

IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]


def configure_cjk_font() -> None:
    plt.rcParams["font.sans-serif"] = [
        "Microsoft JhengHei",
        "Noto Sans CJK TC",
        "Noto Sans TC",
        "WenQuanYi Zen Hei",
        "SimHei",
        "DejaVu Sans",
    ]
    plt.rcParams["axes.unicode_minus"] = False


def load_species_model(ckpt_path: Path, device: torch.device) -> tuple[nn.Module, list[str]]:
    ckpt = torch.load(ckpt_path, map_location=device, weights_only=False)
    class_names = ckpt["class_names"]
    model = models.mobilenet_v2(weights=None)
    in_features = model.classifier[1].in_features
    model.classifier = nn.Sequential(
        nn.Dropout(p=0.3),
        nn.Linear(in_features, len(class_names)),
    )
    model.load_state_dict(ckpt["state_dict"])
    model.to(device).eval()
    return model, class_names


def plot_confusion_matrix(cm: np.ndarray, labels: list[str], out_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(8.5, 7.2), dpi=160)
    im = ax.imshow(cm, interpolation="nearest", cmap=plt.cm.Greens)
    ax.figure.colorbar(im, ax=ax)
    ax.set(
        xticks=np.arange(len(labels)),
        yticks=np.arange(len(labels)),
        xticklabels=labels,
        yticklabels=labels,
        ylabel="真實物種 (True Label)",
        xlabel="模型預測 (Predicted Label)",
        title="台灣常見 8 種植物辨識 — 測試集混淆矩陣 (Confusion Matrix)",
    )
    plt.setp(ax.get_xticklabels(), rotation=35, ha="right", rotation_mode="anchor")

    thresh = cm.max() / 2.0 if cm.max() > 0 else 0.5
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(
                j,
                i,
                format(cm[i, j], "d"),
                ha="center",
                va="center",
                color="white" if cm[i, j] > thresh else "black",
                fontsize=10,
                fontweight="bold",
            )
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path)
    plt.close(fig)


def plot_error_grid(errors: list[dict], out_path: Path, max_items: int = 16) -> None:
    if not errors:
        return
    shown = errors[:max_items]
    cols = min(4, len(shown))
    rows = math.ceil(len(shown) / cols)
    fig, axes = plt.subplots(rows, cols, figsize=(cols * 3.2, rows * 3.4), dpi=140)
    axes_list = np.array(axes).reshape(-1) if isinstance(axes, np.ndarray) else [axes]

    for idx, ax in enumerate(axes_list):
        ax.axis("off")
        if idx >= len(shown):
            continue
        item = shown[idx]
        with Image.open(item["path"]) as img:
            ax.imshow(img.convert("RGB"))
        ax.set_title(
            f"真實: {item['true_zh']}\n預測: {item['pred_zh']} ({item['conf']:.0%})",
            fontsize=9,
            color="#b91c1c",
        )
    fig.suptitle("測試集錯誤分析圖鑑 (Error Analysis)", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def main() -> None:
    configure_cjk_font()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    ckpt_path = MODELS_DIR / "species_mobilenetv2.pth"
    if not ckpt_path.exists():
        raise SystemExit(f"找不到模型權重：{ckpt_path}，請先訓練或從 Colab 下載放入 models/。")

    with PLANTS_JSON.open("r", encoding="utf-8") as f:
        plants_map = {p["id"]: p for p in json.load(f)["plants"]}

    model, class_names = load_species_model(ckpt_path, device)
    zh_labels = [plants_map.get(c, {}).get("name_zh", c) for c in class_names]

    eval_tf = transforms.Compose(
        [
            transforms.Resize(256),
            transforms.CenterCrop(224),
            transforms.ToTensor(),
            transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
        ]
    )
    test_ds = datasets.ImageFolder(SPLIT_DIR / "test", transform=eval_tf)
    test_loader = DataLoader(test_ds, batch_size=32, shuffle=False, num_workers=0)

    y_true: list[int] = []
    y_pred: list[int] = []
    top3_hits = 0
    errors: list[dict] = []

    sample_idx = 0
    with torch.no_grad():
        for x, y in test_loader:
            x = x.to(device)
            probs = torch.softmax(model(x), dim=1).cpu().numpy()
            preds = probs.argmax(axis=1)
            for i in range(len(y)):
                t = int(y[i].item())
                p = int(preds[i])
                top3 = np.argsort(probs[i])[-3:]
                if t in top3:
                    top3_hits += 1
                y_true.append(t)
                y_pred.append(p)
                if t != p:
                    img_path = test_ds.samples[sample_idx][0]
                    errors.append(
                        {
                            "path": img_path,
                            "true_id": class_names[t],
                            "pred_id": class_names[p],
                            "true_zh": zh_labels[t],
                            "pred_zh": zh_labels[p],
                            "conf": float(probs[i, p]),
                        }
                    )
                sample_idx += 1

    acc = accuracy_score(y_true, y_pred)
    top3_acc = top3_hits / max(len(y_true), 1)
    prec = precision_score(y_true, y_pred, average="macro", zero_division=0)
    rec = recall_score(y_true, y_pred, average="macro", zero_division=0)
    f1 = f1_score(y_true, y_pred, average="macro", zero_division=0)
    per_class_rec = recall_score(y_true, y_pred, average=None, labels=list(range(len(class_names))), zero_division=0)

    toxic_recalls = {}
    for idx, cid in enumerate(class_names):
        if plants_map.get(cid, {}).get("risk_level") == "toxic":
            toxic_recalls[zh_labels[idx]] = float(per_class_rec[idx])

    report_text = classification_report(y_true, y_pred, target_names=zh_labels, digits=4, zero_division=0)
    print("=== 獨立測試集 (15%) 評估報告 ===")
    print(report_text)
    print(f"Top-1 Accuracy : {acc:.4f}")
    print(f"Top-3 Accuracy : {top3_acc:.4f}")
    print(f"Macro Precision: {prec:.4f}")
    print(f"Macro Recall   : {rec:.4f}")
    print(f"Macro F1-Score : {f1:.4f}")
    print(f"有毒植物 Recall: {toxic_recalls}")
    print(f"錯誤樣本數     : {len(errors)} / {len(y_true)}")

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    cm = confusion_matrix(y_true, y_pred, labels=list(range(len(class_names))))
    plot_confusion_matrix(cm, zh_labels, REPORTS_DIR / "confusion_matrix.png")
    plot_error_grid(errors, REPORTS_DIR / "error_analysis_grid.png")

    summary = {
        "test_samples": len(y_true),
        "top1_accuracy": round(acc, 4),
        "top3_accuracy": round(top3_acc, 4),
        "macro_precision": round(prec, 4),
        "macro_recall": round(rec, 4),
        "macro_f1": round(f1, 4),
        "toxic_species_recall": {k: round(v, 4) for k, v in toxic_recalls.items()},
        "error_count": len(errors),
    }
    (REPORTS_DIR / "evaluation_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"\n評估圖表已儲存至：{REPORTS_DIR}")


if __name__ == "__main__":
    main()

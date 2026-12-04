"""Safety & ethical guardrails: confidence thresholding and toxic-species escalation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


DEFAULT_CONFIDENCE_THRESHOLD = 0.60


@dataclass
class SafetyAssessment:
    """Result of evaluating model predictions against safety and ethics rules."""

    is_low_confidence: bool
    top1_confidence: float
    confidence_threshold: float
    has_toxic_in_top3: bool
    toxic_candidates: list[dict[str, Any]]
    caution_candidates: list[dict[str, Any]]
    status_level: str  # "danger" | "warning" | "ok"
    headline: str
    advisory_messages: list[str]


def evaluate_safety(
    predictions: list[dict[str, Any]],
    plants_by_id: dict[str, dict[str, Any]],
    threshold: float = DEFAULT_CONFIDENCE_THRESHOLD,
) -> SafetyAssessment:
    """Apply ethical safety rules to Top-K plant predictions.

    Rules:
    1. If Top-1 confidence < threshold, refuse single definitive answer and prompt retake.
    2. Inspect ALL Top-3 candidates: if ANY candidate is marked `risk_level == "toxic"`
       (e.g., 姑婆芋 or 咬人貓), escalate immediately to DANGER even if it ranked #2 or #3.
    3. If Top-1 is 芋頭 (edible) and 姑婆芋 (toxic) is in Top-3 — or even by itself —
       surface explicit disambiguation warnings.
    """
    if not predictions:
        return SafetyAssessment(
            is_low_confidence=True,
            top1_confidence=0.0,
            confidence_threshold=threshold,
            has_toxic_in_top3=False,
            toxic_candidates=[],
            caution_candidates=[],
            status_level="warning",
            headline="尚未取得辨識結果",
            advisory_messages=["請上傳清晰植物照片後重新辨識。"],
        )

    top3 = predictions[:3]
    top1_conf = float(top3[0]["confidence"])
    is_low_conf = top1_conf < threshold

    toxic_candidates: list[dict[str, Any]] = []
    caution_candidates: list[dict[str, Any]] = []
    advisory_messages: list[str] = []

    for rank, pred in enumerate(top3, start=1):
        info = plants_by_id.get(pred["species_id"], {})
        risk = info.get("risk_level", "safe")
        entry = {
            "rank": rank,
            "species_id": pred["species_id"],
            "name_zh": info.get("name_zh", pred["species_id"]),
            "confidence": float(pred["confidence"]),
            "safety_warning": info.get("safety_warning", ""),
            "similar_species": info.get("similar_species", []),
        }
        if risk == "toxic":
            toxic_candidates.append(entry)
        elif risk == "caution":
            caution_candidates.append(entry)

    has_toxic = len(toxic_candidates) > 0

    if has_toxic:
        status_level = "danger"
        names = "、".join(f"{c['name_zh']}（第 {c['rank']} 候選，{c['confidence']:.1%}）" for c in toxic_candidates)
        headline = f"⚠️ 高風險警示：前 3 候選物種包含有毒／危險植物 — {names}"
        for c in toxic_candidates:
            advisory_messages.append(f"【{c['name_zh']}】{c['safety_warning']}")
    elif is_low_conf:
        status_level = "warning"
        headline = f"辨識信心偏低（最高 {top1_conf:.1%} < 門檻 {threshold:.0%}），系統不建議直接採信單一結果"
    else:
        status_level = "ok"
        top1_name = plants_by_id.get(top3[0]["species_id"], {}).get("name_zh", top3[0]["species_id"])
        headline = f"模型判定最可能為「{top1_name}」（信心分數 {top1_conf:.1%}）"

    if is_low_conf:
        advisory_messages.append(
            "畫面可能光線不足、背景過於雜亂、葉片不完整，或此植物不在目前收錄的 8 種台灣植物清單內。"
            "建議靠近拍攝單一清晰葉片／花朵，並對照下方前 3 候選特徵。"
        )

    # Extra safeguard: if Top-1 is Taro (芋頭), always remind about Giant Taro (姑婆芋)
    if top3[0]["species_id"] == "taro" and not any(c["species_id"] == "giant_taro" for c in toxic_candidates):
        taro_warn = plants_by_id.get("taro", {}).get("safety_warning", "")
        if taro_warn:
            advisory_messages.append(f"【易混淆特別提醒】{taro_warn}")

    return SafetyAssessment(
        is_low_confidence=is_low_conf,
        top1_confidence=top1_conf,
        confidence_threshold=threshold,
        has_toxic_in_top3=has_toxic,
        toxic_candidates=toxic_candidates,
        caution_candidates=caution_candidates,
        status_level=status_level,
        headline=headline,
        advisory_messages=advisory_messages,
    )

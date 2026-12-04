"""Local offline plant guide renderer & knowledge-base Q&A engine (zero external API required)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.predictor import HealthPrediction
from src.safety import SafetyAssessment


@dataclass
class GuideResponse:
    """Output from the local structured knowledge base."""

    used_genai: bool
    fallback_reason: str | None
    markdown_text: str


class PlantGenAIGuide:
    """Pure-local knowledge-base guide & Q&A responder grounded in verified data/plants.json."""

    def __init__(self, api_key: str | None = None, model_name: str | None = None) -> None:
        self.api_key = ""
        self.model_name = "local-knowledge-base"

    @property
    def is_configured(self) -> bool:
        return False

    def generate_guide(
        self,
        clean_image_bytes: bytes,
        predictions: list[dict[str, Any]],
        plants_by_id: dict[str, dict[str, Any]],
        safety: SafetyAssessment,
        health: HealthPrediction,
        enable_genai: bool = False,
    ) -> GuideResponse:
        return GuideResponse(
            used_genai=False,
            fallback_reason=None,
            markdown_text=self.render_offline_guide(predictions, plants_by_id, safety, health),
        )

    def answer_followup(
        self,
        question: str,
        predictions: list[dict[str, Any]],
        plants_by_id: dict[str, dict[str, Any]],
        safety: SafetyAssessment,
        health: HealthPrediction,
        enable_genai: bool = False,
    ) -> GuideResponse:
        return GuideResponse(
            used_genai=False,
            fallback_reason=None,
            markdown_text=self._offline_followup(question, predictions, plants_by_id, health),
        )

    @staticmethod
    def render_offline_guide(
        predictions: list[dict[str, Any]],
        plants_by_id: dict[str, dict[str, Any]],
        safety: SafetyAssessment,
        health: HealthPrediction,
    ) -> str:
        """Structured, zero-hallucination encyclopedia report rendered purely from local plants.json."""
        if not predictions:
            return "目前尚未載入本地物種分類模型（`models/species_mobilenetv2.pth`）。"

        top1 = predictions[0]
        doc = plants_by_id.get(top1["species_id"], {})
        if not doc:
            return "知識庫中找不到對應植物資料。"

        lines = [
            f"### 🌿 {doc['name_zh']}（*{doc['scientific_name']}*）",
            f"- **科別**：{doc['family']}",
            f"- **安全標示**：{doc['risk_badge']}",
            f"- **模型信心分數**：`{top1['confidence']:.1%}`"
            + ("（⚠️ 低於信心門檻，請務必對照前 3 候選物種）" if safety.is_low_confidence else ""),
            "",
            "#### 🔍 關鍵辨識特徵",
        ]
        for feat in doc.get("features", []):
            lines.append(f"- {feat}")

        lines.extend(
            [
                "",
                "#### 🗺️ 生長環境與用途",
                f"- **生長環境**：{doc.get('environment', '—')}",
                f"- **常見用途**：{doc.get('uses', '—')}",
                "",
                "#### ⚠️ 安全與注意事項",
                f"- {doc.get('safety_warning', '僅供觀察學習，切勿隨意採食。')}",
            ]
        )

        similars = doc.get("similar_species", [])
        if similars:
            lines.append("")
            lines.append("#### 🆚 易混淆相似植物比較")
            for sim in similars:
                lines.append(f"- **{sim['name']}**：{sim['difference']}")

        lines.extend(
            [
                "",
                "#### 🍃 葉片健康初步觀察（本地雙模型推論）",
                f"- **狀態**：{health.label_zh}" + (f"（信心 `{health.confidence:.1%}`）" if health.confidence > 0 else ""),
                f"- **說明**：{health.detail}",
                "",
                f"*資料來源：{'、'.join(doc.get('sources', []))}*",
            ]
        )
        return "\n".join(lines)

    @staticmethod
    def _offline_followup(
        question: str,
        predictions: list[dict[str, Any]],
        plants_by_id: dict[str, dict[str, Any]],
        health: HealthPrediction | None = None,
    ) -> str:
        # Check if user explicitly named one of the 8 species in the question
        target_doc = None
        for doc in plants_by_id.values():
            if doc["name_zh"] in question:
                target_doc = doc
                break
        if target_doc is None and predictions:
            target_doc = plants_by_id.get(predictions[0]["species_id"])
        if target_doc is None:
            return "請先上傳圖片完成辨識，或在問題中直接輸入收錄的台灣植物名稱（如姑婆芋、咬人貓、台灣欒樹）。"

        name = target_doc["name_zh"]
        if any(k in question for k in ["毒", "吃", "食", "安全", "摸", "碰", "危險"]):
            return (
                f"**⚠️ 【{name} — 安全與毒性提醒】**\n\n"
                f"- **風險等級**：{target_doc['risk_badge']}\n"
                f"- **注意事項**：{target_doc['safety_warning']}"
            )
        if any(k in question for k in ["分", "像", "差", "比較", "混淆", "水滴", "滴水"]):
            sims = target_doc.get("similar_species", [])
            if sims:
                body = "\n".join(f"- **{s['name']}**：{s['difference']}" for s in sims)
                return f"**🆚 【{name} — 易混淆相似植物分辨】**\n\n{body}"
        if any(k in question for k in ["哪裡", "環境", "分布", "海拔", "地點"]):
            return f"**🗺️ 【{name} — 生長環境】**\n\n{target_doc.get('environment', '')}"
        if any(k in question for k in ["用途", "功用", "幹嘛", "做什麼"]):
            return f"**🌱 【{name} — 常見用途】**\n\n{target_doc.get('uses', '')}"
        if any(k in question for k in ["健康", "病", "黃", "斑", "蟲"]):
            h_line = f"- **本張照片檢測結果**：{health.label_zh}（信心 `{health.confidence:.1%}`）\n- {health.detail}\n" if health else ""
            return (
                f"**🍃 【葉片健康初步觀察】**\n\n{h_line}"
                "- **提醒**：單憑照片僅能觀察外觀枯黃、病斑或異常色塊，無法確診農業病害；若需專業防治建議請洽農業改良場。"
            )

        feats = "\n".join(f"- {f}" for f in target_doc.get("features", []))
        return (
            f"**📖 【{name}（*{target_doc['scientific_name']}*）重點摘要】**\n\n"
            f"**辨識特徵**：\n{feats}\n\n"
            f"**生長環境**：{target_doc.get('environment', '')}\n\n"
            f"**安全提醒**：{target_doc.get('safety_warning', '')}"
        )

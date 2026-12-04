"""Taiwan Plant AI — Pure Local Offline Dual-Model Web Application (Zero Cloud Upload).

Run locally:
    streamlit run app.py
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

from src.genai_guide import PlantGenAIGuide
from src.predictor import LocalPlantPredictor
from src.privacy import sanitize_image
from src.safety import DEFAULT_CONFIDENCE_THRESHOLD, evaluate_safety

PROJECT_ROOT = Path(__file__).resolve().parent
PLANTS_JSON = PROJECT_ROOT / "data" / "plants.json"
MODELS_DIR = PROJECT_ROOT / "models"
REPORTS_DIR = PROJECT_ROOT / "reports"
LICENSE_CSV = PROJECT_ROOT / "data" / "dataset_licenses.csv"

st.set_page_config(
    page_title="AI 台灣常見植物辨識系統",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_data
def load_plants_db() -> tuple[dict, list[dict], dict[str, dict]]:
    data = json.loads(PLANTS_JSON.read_text(encoding="utf-8"))
    plants = data["plants"]
    by_id = {p["id"]: p for p in plants}
    return data["metadata"], plants, by_id


@st.cache_resource
def load_predictor() -> LocalPlantPredictor:
    return LocalPlantPredictor(MODELS_DIR)


def reset_session() -> None:
    for key in ["last_result", "chat_history", "last_image_hash", "last_guide"]:
        st.session_state.pop(key, None)


def main() -> None:
    meta, plants_list, plants_by_id = load_plants_db()
    predictor = load_predictor()
    guide_client = PlantGenAIGuide()

    # ---------------- Sidebar ----------------
    with st.sidebar:
        st.title("🌿 系統設定與狀態")
        st.caption("100% 本地端離線推論｜零雲端上傳")

        threshold = st.slider(
            "低信心拒答門檻",
            min_value=0.30,
            max_value=0.90,
            value=DEFAULT_CONFIDENCE_THRESHOLD,
            step=0.05,
            help="當最高信心分數低於此門檻時，系統將提示無法確定並要求重拍。",
        )

        st.divider()
        st.subheader("⚙️ 本地自訓模型狀態")
        if predictor.has_species_model:
            st.success(f"物種分類模型已就緒：{predictor.species_model_label}（{len(predictor.species_classes)} 類）")
        else:
            st.error("缺少物種模型檔（`models/species_efficientnet_b0_v2.pth` 或 `species_mobilenetv2.pth`）")

        if predictor.has_health_model:
            st.success("葉片健康分類模型已就緒（健康 vs. 異常）")
        else:
            st.info("未載入健康 CNN，將使用備援色彩分析")

        st.success("🔒 純本地離線運行（登山無訊號亦可使用）")

        st.divider()
        if st.button("🗑️ 一鍵清除上傳紀錄與查詢", use_container_width=True):
            reset_session()
            st.rerun()

        st.caption("🛡️ 隱私設計：圖片全程僅於本機記憶體即時移除 EXIF／GPS 並推論，不傳送至任何外部伺服器，亦不寫入硬碟。")

    # ---------------- Header ----------------
    st.title("🌿 AI 台灣常見植物辨識與生態導覽系統")
    st.caption(
        "結合 **PyTorch MobileNetV2 雙模型離線辨識（物種＋葉片健康）**、"
        "**自動清除 EXIF/GPS 隱私保護** 與 **高風險有毒植物防誤判警示**"
    )

    tab_identify, tab_guide, tab_metrics = st.tabs(
        ["📸 拍照辨識與圖鑑導覽", "📚 8 種收錄植物與有毒分辨圖鑑", "📊 模型評估與資料授權透明頁"]
    )

    # ---------------- Tab 1: Identify ----------------
    with tab_identify:
        input_method = st.radio("選擇圖片輸入方式", ["📁 上傳植物照片", "📷 使用相機即時拍攝"], horizontal=True)
        uploaded_file = (
            st.file_uploader("請上傳清晰的植物葉片、花朵或植株照片（JPG / PNG）", type=["jpg", "jpeg", "png", "webp"])
            if input_method.startswith("📁")
            else st.camera_input("請對準植物葉片或花朵拍攝")
        )

        if uploaded_file is not None:
            raw_bytes = uploaded_file.getvalue()
            img_hash = hash(raw_bytes)
            privacy_res = sanitize_image(raw_bytes)

            col_img, col_res = st.columns([1, 1.35], gap="large")
            with col_img:
                st.image(privacy_res.clean_image, caption="已清除中繼資料之本機推論影像", use_container_width=True)
                if privacy_res.had_gps:
                    st.success(f"🛡️ 隱私保護完成：已偵測並永久移除 GPS 定位與 {privacy_res.removed_tag_count} 項 EXIF 資訊")
                elif privacy_res.had_exif:
                    st.success(f"🛡️ 隱私保護完成：已移除 {privacy_res.removed_tag_count} 項 EXIF 裝置資訊（無 GPS）")
                else:
                    st.info("🛡️ 隱私檢查完成：此影像不含 EXIF／GPS 資訊，且全程於本機記憶體推論不留存。")

            with col_res:
                if not predictor.has_species_model:
                    st.error("尚未載入物種分類模型 `models/species_mobilenetv2.pth`，請確認 `models/` 資料夾完整。")
                else:
                    predictions = predictor.predict_species(privacy_res.clean_image, top_k=3)
                    health_pred = predictor.predict_health(privacy_res.clean_image)
                    safety = evaluate_safety(predictions, plants_by_id, threshold=threshold)

                    # 1. Safety Banner
                    if safety.status_level == "danger":
                        st.error(safety.headline)
                    elif safety.status_level == "warning":
                        st.warning(safety.headline)
                    else:
                        st.success(safety.headline)

                    for msg in safety.advisory_messages:
                        if safety.status_level == "danger":
                            st.error(msg)
                        else:
                            st.warning(msg)

                    # 2. Top-3 Confidence Bars
                    st.subheader("🎯 Top-3 候選物種與信心分數")
                    for rank, pred in enumerate(predictions, start=1):
                        info = plants_by_id.get(pred["species_id"], {})
                        zh_name = info.get("name_zh", pred["species_id"])
                        risk_tag = " 🔴有毒" if info.get("risk_level") == "toxic" else ""
                        conf = pred["confidence"]
                        st.write(f"**#{rank} {zh_name}**（*{info.get('scientific_name', '')}*）{risk_tag} — `{conf:.1%}`")
                        st.progress(min(max(conf, 0.0), 1.0))

                    # 3. Leaf Health Summary
                    st.subheader("🍃 葉片健康初檢（本地 CNN 模型）")
                    if health_pred.label == "abnormal":
                        st.warning(f"**{health_pred.label_zh}**（信心 `{health_pred.confidence:.1%}`）\n\n{health_pred.detail}")
                    elif health_pred.label == "healthy":
                        st.info(f"**{health_pred.label_zh}**（信心 `{health_pred.confidence:.1%}`）\n\n{health_pred.detail}")
                    else:
                        st.caption(f"{health_pred.label_zh}：{health_pred.detail}")

            # 4. Structured Local Plant Guide
            if predictor.has_species_model:
                st.divider()
                if st.session_state.get("last_image_hash") != img_hash:
                    guide_res = guide_client.generate_guide(
                        clean_image_bytes=privacy_res.clean_bytes,
                        predictions=predictions,
                        plants_by_id=plants_by_id,
                        safety=safety,
                        health=health_pred,
                    )
                    st.session_state["last_image_hash"] = img_hash
                    st.session_state["last_guide"] = guide_res
                    st.session_state["chat_history"] = []

                guide_res = st.session_state["last_guide"]
                st.subheader("📖 台灣植物生態導覽與安全說明")
                st.markdown(guide_res.markdown_text)

                # 5. Local Knowledge-Base Quick Q&A
                st.divider()
                st.subheader("💬 本地植物知識庫快速查詢")
                q_cols = st.columns(4)
                quick_questions = [
                    "這個植物有毒或可以吃嗎？",
                    "怎麼分辨易混淆的相似植物？",
                    "它通常生長在哪裡？",
                    "葉片健康狀況怎麼看？",
                ]
                selected_quick = None
                for idx, q_text in enumerate(quick_questions):
                    if q_cols[idx].button(q_text, use_container_width=True):
                        selected_quick = q_text

                for role, content in st.session_state.get("chat_history", []):
                    with st.chat_message(role):
                        st.markdown(content)

                user_q = st.chat_input("輸入關鍵字查詢（如：毒性、分辨、生長環境、用途、姑婆芋）...") or selected_quick
                if user_q:
                    st.session_state["chat_history"].append(("user", user_q))
                    ans = guide_client.answer_followup(
                        question=user_q,
                        predictions=predictions,
                        plants_by_id=plants_by_id,
                        safety=safety,
                        health=health_pred,
                    )
                    st.session_state["chat_history"].append(("assistant", ans.markdown_text))
                    st.rerun()
        else:
            st.info("👆 請上傳一張台灣植物照片或使用相機拍攝，系統將於本機立即去除 GPS 隱私資訊並進行物種與葉片健康辨識！")

        st.divider()
        st.caption(f"⚠️ **免責聲明**：{meta['general_disclaimer']}")

    # ---------------- Tab 2: Plant Encyclopedia ----------------
    with tab_guide:
        st.subheader("📚 系統收錄之 8 種台灣常見植物（含高風險有毒對照組）")
        risk_filter = st.multiselect(
            "依安全風險篩選",
            options=["toxic", "caution", "safe"],
            default=["toxic", "caution", "safe"],
            format_func=lambda r: {"toxic": "🔴 高風險有毒／劇痛", "caution": "🟡 留意刺激／不可食", "safe": "🟢 一般觀賞"}[r],
        )
        for p in plants_list:
            if p["risk_level"] not in risk_filter:
                continue
            with st.expander(f"{p['name_zh']}（{p['scientific_name']}） — {p['risk_badge']}", expanded=(p["risk_level"] == "toxic")):
                st.markdown(f"**科別**：{p['family']}  |  **生長環境**：{p['environment']}")
                st.markdown("**辨識特徵**：")
                for feat in p["features"]:
                    st.markdown(f"- {feat}")
                if p["risk_level"] == "toxic":
                    st.error(p["safety_warning"])
                else:
                    st.warning(p["safety_warning"])
                if p.get("similar_species"):
                    st.markdown("**易混淆相似物種對照**：")
                    for s in p["similar_species"]:
                        st.markdown(f"- **{s['name']}**：{s['difference']}")
                st.caption(f"參考資料：{'、'.join(p.get('sources', []))}")

    # ---------------- Tab 3: Metrics & Ethics Audit ----------------
    with tab_metrics:
        st.subheader("📊 模型評估指標、混淆矩陣與錯誤分析")
        summary_path = REPORTS_DIR / "evaluation_summary.json"
        v1_summary_path = REPORTS_DIR / "evaluation_summary_v1.json"
        health_path = REPORTS_DIR / "health_evaluation.json"
        if summary_path.exists():
            summary = json.loads(summary_path.read_text(encoding="utf-8"))
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("物種 Top-1 準確率", f"{summary['top1_accuracy']:.1%}")
            c2.metric("物種 Top-3 準確率", f"{summary['top3_accuracy']:.1%}")
            c3.metric("物種 Macro F1-Score", f"{summary['macro_f1']:.1%}")
            if health_path.exists():
                h_sum = json.loads(health_path.read_text(encoding="utf-8"))
                c4.metric("葉片健康測試集準確率", f"{h_sum['test_acc']:.1%}")
            else:
                c4.metric("測試集總樣本數", f"{summary['test_samples']} 張")

            # Show automatic v1 vs v2 comparison table when v2 has been trained
            if v1_summary_path.exists() and summary.get("model_version") == "v2":
                v1_sum = json.loads(v1_summary_path.read_text(encoding="utf-8"))
                st.subheader("🚀 模型迭代對照：v1 (MobileNetV2) vs. v2 (EfficientNet-B0 優化版)")
                comp_df = pd.DataFrame(
                    [
                        {
                            "版本": "v1 (MobileNetV2, 100張/類)",
                            "Top-1 準確率": f"{v1_sum['top1_accuracy']:.2%}",
                            "Top-3 準確率": f"{v1_sum['top3_accuracy']:.2%}",
                            "Macro F1": f"{v1_sum['macro_f1']:.2%}",
                            "姑婆芋 Recall": f"{v1_sum.get('toxic_species_recall', {}).get('姑婆芋', 0):.2%}",
                            "咬人貓 Recall": f"{v1_sum.get('toxic_species_recall', {}).get('咬人貓', 0):.2%}",
                        },
                        {
                            "版本": "v2 (EfficientNet-B0 + 200張/類 + 兩階段微調 + TTA)",
                            "Top-1 準確率": f"{summary['top1_accuracy']:.2%}",
                            "Top-3 準確率": f"{summary['top3_accuracy']:.2%}",
                            "Macro F1": f"{summary['macro_f1']:.2%}",
                            "姑婆芋 Recall": f"{summary.get('toxic_species_recall', {}).get('姑婆芋', 0):.2%}",
                            "咬人貓 Recall": f"{summary.get('toxic_species_recall', {}).get('咬人貓', 0):.2%}",
                        },
                    ]
                )
                st.dataframe(comp_df, use_container_width=True, hide_index=True)

            if summary.get("toxic_species_recall"):
                st.success(
                    "🔴 高風險有毒植物專屬 Recall："
                    + " ｜ ".join(f"**{k}**: `{v:.1%}`" for k, v in summary["toxic_species_recall"].items())
                )

            col_cm, col_curve = st.columns(2)
            cm_img = REPORTS_DIR / "confusion_matrix.png"
            curve_img = REPORTS_DIR / "species_training_curve.png"
            if cm_img.exists():
                col_cm.image(str(cm_img), caption="測試集 8×8 混淆矩陣", use_container_width=True)
            if curve_img.exists():
                col_curve.image(str(curve_img), caption="MobileNetV2 遷移學習訓練曲線", use_container_width=True)

            err_img = REPORTS_DIR / "error_analysis_grid.png"
            if err_img.exists():
                st.image(str(err_img), caption="測試集錯誤分析圖鑑（Error Analysis）", use_container_width=True)
        else:
            st.info("尚未放入評估結果圖表。")

        st.divider()
        st.subheader("📜 資料集合法開放授權稽核表（iNaturalist CC 授權紀錄）")
        if LICENSE_CSV.exists():
            df_lic = pd.read_csv(LICENSE_CSV)
            st.write(f"共收錄 **{len(df_lic)}** 張具明確開放授權之影像，授權分布：")
            st.write(df_lic["license"].value_counts().to_dict())
            st.dataframe(df_lic.head(30), use_container_width=True)
        else:
            st.info("尚未放入資料授權稽核表。")


if __name__ == "__main__":
    main()

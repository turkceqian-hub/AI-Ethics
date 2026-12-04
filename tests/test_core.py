"""Automated unit tests verifying privacy EXIF stripping, safety guardrails, plants DB, and offline fallback."""

from __future__ import annotations

import io
import json
import sys
from pathlib import Path

from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.genai_guide import PlantGenAIGuide
from src.predictor import HealthPrediction, LocalPlantPredictor
from src.privacy import EXIF_GPS_TAG_ID, sanitize_image
from src.safety import evaluate_safety


def test_plants_json_schema() -> None:
    data = json.loads((PROJECT_ROOT / "data" / "plants.json").read_text(encoding="utf-8"))
    plants = data["plants"]
    assert len(plants) == 8, f"Expected 8 species, got {len(plants)}"
    ids = {p["id"] for p in plants}
    assert {"giant_taro", "taro", "stinging_nettle_tw"}.issubset(ids)
    toxic_ids = {p["id"] for p in plants if p["risk_level"] == "toxic"}
    assert toxic_ids == {"giant_taro", "stinging_nettle_tw"}
    print("[PASS] plants.json schema & 8 species verified")


def test_privacy_strips_exif_and_gps() -> None:
    img = Image.new("RGB", (200, 150), color=(34, 139, 34))
    exif = Image.Exif()
    exif[271] = "TestPhone"
    exif[EXIF_GPS_TAG_ID] = {1: "N", 2: (25.0, 2.0, 0.0)}
    buf = io.BytesIO()
    img.save(buf, format="JPEG", exif=exif)

    res = sanitize_image(buf.getvalue())
    assert res.had_exif is True
    assert res.had_gps is True
    assert res.removed_tag_count >= 2

    with Image.open(io.BytesIO(res.clean_bytes)) as clean:
        assert len(clean.getexif()) == 0, "Sanitized image still contains EXIF!"
    print("[PASS] privacy.py EXIF & GPS stripping verified")


def test_safety_toxic_escalation_and_low_confidence() -> None:
    plants = json.loads((PROJECT_ROOT / "data" / "plants.json").read_text(encoding="utf-8"))["plants"]
    by_id = {p["id"]: p for p in plants}

    # Case 1: Taro ranked #1, Giant Taro ranked #2 -> MUST escalate to DANGER!
    preds = [
        {"species_id": "taro", "confidence": 0.72},
        {"species_id": "giant_taro", "confidence": 0.21},
        {"species_id": "chinese_banyan", "confidence": 0.04},
    ]
    s1 = evaluate_safety(preds, by_id, threshold=0.60)
    assert s1.status_level == "danger"
    assert s1.has_toxic_in_top3 is True
    assert s1.toxic_candidates[0]["species_id"] == "giant_taro"

    # Case 2: Low confidence non-toxic -> MUST warn & refuse definitive claim
    preds_low = [
        {"species_id": "camphor_tree", "confidence": 0.42},
        {"species_id": "chinese_banyan", "confidence": 0.31},
        {"species_id": "taiwan_golden_rain_tree", "confidence": 0.15},
    ]
    s2 = evaluate_safety(preds_low, by_id, threshold=0.60)
    assert s2.status_level == "warning"
    assert s2.is_low_confidence is True
    print("[PASS] safety.py toxic escalation & low-confidence refusal verified")


def test_genai_offline_fallback() -> None:
    plants = json.loads((PROJECT_ROOT / "data" / "plants.json").read_text(encoding="utf-8"))["plants"]
    by_id = {p["id"]: p for p in plants}
    preds = [{"species_id": "giant_taro", "confidence": 0.88}]
    safety = evaluate_safety(preds, by_id)
    health = HealthPrediction("healthy", "外觀健康", 0.82, "color_heuristic_fallback", "測試說明")

    guide = PlantGenAIGuide(api_key="")
    res = guide.generate_guide(b"fake", preds, by_id, safety, health, enable_genai=True)
    assert res.used_genai is False
    assert "姑婆芋" in res.markdown_text
    assert "草酸鈣" in res.markdown_text

    # Also test color heuristic fallback on a green synthetic leaf image
    green_img = Image.new("RGB", (224, 224), color=(40, 160, 50))
    h_res = LocalPlantPredictor._color_heuristic_health(green_img)
    assert h_res.label == "healthy"
    print("[PASS] genai_guide.py offline fallback & heuristic leaf health verified")


def test_colab_notebook_valid_json() -> None:
    nb_path = PROJECT_ROOT / "notebooks" / "Taiwan_Plant_AI_Colab_GPU.ipynb"
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    assert nb["nbformat"] == 4
    assert len(nb["cells"]) >= 10
    print("[PASS] Colab GPU notebook valid JSON verified")


if __name__ == "__main__":
    test_plants_json_schema()
    test_privacy_strips_exif_and_gps()
    test_safety_toxic_escalation_and_low_confidence()
    test_genai_offline_fallback()
    test_colab_notebook_valid_json()
    print("\nALL CORE TESTS PASSED!")

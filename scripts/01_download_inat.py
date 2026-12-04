"""Download CC-licensed Taiwan plant images from iNaturalist API with full license audit.

Usage:
    python scripts/01_download_inat.py --per-class 100

Outputs:
    - data/raw/<species_id>/<obs_id>_<photo_id>.jpg
    - data/dataset_licenses.csv  (for data ethics & copyright compliance verification)
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import time
from pathlib import Path

import requests
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PLANTS_JSON = PROJECT_ROOT / "data" / "plants.json"
RAW_DIR = PROJECT_ROOT / "data" / "raw"
LICENSE_CSV = PROJECT_ROOT / "data" / "dataset_licenses.csv"

INAT_API = "https://api.inaturalist.org/v1/observations"
TAIWAN_PLACE_ID = 7887
ALLOWED_LICENSES = "cc0,cc-by,cc-by-nc"
USER_AGENT = "TaiwanPlantAI-UniversityProject/1.0 (Educational Research)"


def fetch_observations(
    taxon_id: int,
    target_count: int,
    require_research_grade: bool = True,
    place_id: int | None = TAIWAN_PLACE_ID,
) -> list[dict]:
    """Fetch CC-licensed observations for a taxon from iNaturalist."""
    records: list[dict] = []
    seen_photo_ids: set[int] = set()
    page = 1

    while len(records) < target_count and page <= 15:
        params = {
            "taxon_id": taxon_id,
            "photos": "true",
            "photo_license": ALLOWED_LICENSES,
            "per_page": 100,
            "page": page,
            "order": "desc",
            "order_by": "votes",
        }
        if place_id is not None:
            params["place_id"] = place_id
        if require_research_grade:
            params["quality_grade"] = "research"

        resp = requests.get(
            INAT_API,
            params=params,
            headers={"User-Agent": USER_AGENT},
            timeout=20,
        )
        resp.raise_for_status()
        results = resp.json().get("results", [])
        if not results:
            break

        for obs in results:
            obs_id = obs.get("id")
            user_login = (obs.get("user") or {}).get("login", "unknown")
            obs_url = obs.get("uri") or f"https://www.inaturalist.org/observations/{obs_id}"
            photos = obs.get("photos") or []
            # Take at most 2 photos per observation to maximize visual diversity
            taken_for_obs = 0
            for photo in photos:
                if taken_for_obs >= 2:
                    break
                pid = photo.get("id")
                lic = (photo.get("license_code") or "").lower()
                raw_url = photo.get("url") or ""
                if not pid or pid in seen_photo_ids or not raw_url:
                    continue
                if lic not in {"cc0", "cc-by", "cc-by-nc"}:
                    continue
                medium_url = raw_url.replace("square.", "medium.")
                seen_photo_ids.add(pid)
                records.append(
                    {
                        "observation_id": obs_id,
                        "photo_id": pid,
                        "license": lic.upper(),
                        "observer": user_login,
                        "observation_url": obs_url,
                        "image_url": medium_url,
                        "region": "Taiwan" if place_id == TAIWAN_PLACE_ID else "Global",
                    }
                )
                taken_for_obs += 1
                if len(records) >= target_count:
                    break
            if len(records) >= target_count:
                break

        page += 1
        time.sleep(0.8)  # Polite rate limiting for iNaturalist API

    return records


def download_and_verify_image(url: str, dest: Path) -> bool:
    """Download an image, verify it is a valid RGB image >= 100px, and save cleanly."""
    try:
        resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=20)
        resp.raise_for_status()
        with Image.open(io.BytesIO(resp.content)) as img:
            rgb = img.convert("RGB")
            if min(rgb.size) < 100:
                return False
            dest.parent.mkdir(parents=True, exist_ok=True)
            rgb.save(dest, format="JPEG", quality=90)
        return True
    except Exception:
        return False


def main() -> None:
    parser = argparse.ArgumentParser(description="Download CC-licensed Taiwan plant dataset from iNaturalist.")
    parser.add_argument("--per-class", type=int, default=100, help="Target images per plant species (default: 100)")
    args = parser.parse_args()

    with PLANTS_JSON.open("r", encoding="utf-8") as f:
        plants = json.load(f)["plants"]

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    license_rows: list[dict] = []

    for plant in plants:
        pid = plant["id"]
        name_zh = plant["name_zh"]
        taxon_id = plant["inat_taxon_id"]
        req_rg = plant.get("inat_require_research_grade", True)
        species_dir = RAW_DIR / pid
        species_dir.mkdir(parents=True, exist_ok=True)

        print(f"\n[下載中] {name_zh} ({pid}, taxon_id={taxon_id}) — 目標 {args.per_class} 張...")
        candidates = fetch_observations(
            taxon_id=taxon_id,
            target_count=int(args.per_class * 1.25),
            require_research_grade=req_rg,
            place_id=TAIWAN_PLACE_ID,
        )
        if len(candidates) < args.per_class:
            print(f"  -> 台灣區符合條件共 {len(candidates)} 張，補充全球研究級 CC 授權照片...")
            extra = fetch_observations(
                taxon_id=taxon_id,
                target_count=args.per_class - len(candidates) + 20,
                require_research_grade=True,
                place_id=None,
            )
            seen = {c["photo_id"] for c in candidates}
            for item in extra:
                if item["photo_id"] not in seen:
                    candidates.append(item)

        saved = 0
        for item in candidates:
            if saved >= args.per_class:
                break
            filename = f"obs{item['observation_id']}_p{item['photo_id']}.jpg"
            dest = species_dir / filename
            if dest.exists():
                ok = True
            else:
                ok = download_and_verify_image(item["image_url"], dest)
                time.sleep(0.15)
            if ok:
                saved += 1
                license_rows.append(
                    {
                        "species_id": pid,
                        "species_zh": name_zh,
                        "filename": f"{pid}/{filename}",
                        "observation_id": item["observation_id"],
                        "photo_id": item["photo_id"],
                        "license": item["license"],
                        "observer": item["observer"],
                        "region": item["region"],
                        "observation_url": item["observation_url"],
                        "image_url": item["image_url"],
                    }
                )
        print(f"  [完成] {name_zh}: 成功取得 {saved} 張合法授權影像")

    with LICENSE_CSV.open("w", newline="", encoding="utf-8-sig") as f:
        fieldnames = [
            "species_id",
            "species_zh",
            "filename",
            "observation_id",
            "photo_id",
            "license",
            "observer",
            "region",
            "observation_url",
            "image_url",
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(license_rows)

    print(f"\n全部完成！共紀錄 {len(license_rows)} 筆授權資料於：{LICENSE_CSV}")


if __name__ == "__main__":
    main()

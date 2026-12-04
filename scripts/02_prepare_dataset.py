"""Validate images and perform stratified 70/15/15 split (grouped by observation_id to avoid data leakage).

Usage:
    python scripts/02_prepare_dataset.py --seed 42
"""

from __future__ import annotations

import argparse
import hashlib
import random
import re
import shutil
from collections import defaultdict
from pathlib import Path

from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
SPLIT_DIR = PROJECT_ROOT / "data" / "split"
OBS_PATTERN = re.compile(r"^obs(\d+)_")


def md5_bytes(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def is_valid_image(path: Path) -> bool:
    try:
        with Image.open(path) as img:
            img.verify()
        with Image.open(path) as img:
            return min(img.size) >= 100
    except Exception:
        return False


def group_key(path: Path) -> str:
    """Group burst photos from the same iNaturalist observation together to prevent leakage."""
    m = OBS_PATTERN.match(path.name)
    return m.group(1) if m else path.stem


def split_groups(groups: list[list[Path]], rng: random.Random) -> tuple[list[Path], list[Path], list[Path]]:
    """Assign whole observation groups to train (70%), val (15%), test (15%)."""
    shuffled = list(groups)
    rng.shuffle(shuffled)
    total_imgs = sum(len(g) for g in shuffled)
    target_val = max(1, round(total_imgs * 0.15))
    target_test = max(1, round(total_imgs * 0.15))

    train_files: list[Path] = []
    val_files: list[Path] = []
    test_files: list[Path] = []

    for g in shuffled:
        if len(test_files) < target_test:
            test_files.extend(g)
        elif len(val_files) < target_val:
            val_files.extend(g)
        else:
            train_files.extend(g)

    return train_files, val_files, test_files


def main() -> None:
    parser = argparse.ArgumentParser(description="Clean and split dataset into 70/15/15 train/val/test.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed (default: 42)")
    args = parser.parse_args()

    if not RAW_DIR.exists():
        raise SystemExit(f"找不到原始資料夾：{RAW_DIR}，請先執行 scripts/01_download_inat.py")

    if SPLIT_DIR.exists():
        shutil.rmtree(SPLIT_DIR)

    rng = random.Random(args.seed)
    species_dirs = sorted(d for d in RAW_DIR.iterdir() if d.is_dir())

    print(f"{'物種 ID':26s} | {'有效':>4s} | {'Train':>5s} | {'Val':>4s} | {'Test':>4s}")
    print("-" * 56)

    totals = {"valid": 0, "train": 0, "val": 0, "test": 0}

    for sp_dir in species_dirs:
        seen_hashes: set[str] = set()
        grouped: dict[str, list[Path]] = defaultdict(list)

        for img_path in sorted(sp_dir.glob("*")):
            if img_path.suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
                continue
            if not is_valid_image(img_path):
                continue
            h = md5_bytes(img_path)
            if h in seen_hashes:
                continue
            seen_hashes.add(h)
            grouped[group_key(img_path)].append(img_path)

        train_f, val_f, test_f = split_groups(list(grouped.values()), rng)
        for split_name, files in [("train", train_f), ("val", val_f), ("test", test_f)]:
            out_dir = SPLIT_DIR / split_name / sp_dir.name
            out_dir.mkdir(parents=True, exist_ok=True)
            for src in files:
                shutil.copy2(src, out_dir / src.name)

        n_valid = len(train_f) + len(val_f) + len(test_f)
        totals["valid"] += n_valid
        totals["train"] += len(train_f)
        totals["val"] += len(val_f)
        totals["test"] += len(test_f)
        print(f"{sp_dir.name:26s} | {n_valid:4d} | {len(train_f):5d} | {len(val_f):4d} | {len(test_f):4d}")

    print("-" * 56)
    print(
        f"{'TOTAL':26s} | {totals['valid']:4d} | {totals['train']:5d} | "
        f"{totals['val']:4d} | {totals['test']:4d}"
    )
    print(f"\n資料集切分完成！輸出位置：{SPLIT_DIR}")


if __name__ == "__main__":
    main()

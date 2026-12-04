#!/usr/bin/env bash
set -e

cd "$(dirname "$0")"

if ! command -v python3 >/dev/null 2>&1; then
  echo "[Error] Python 3.10+ not found. Please install Python 3 first."
  exit 1
fi

if [ ! -d ".venv" ]; then
  echo "[1/3] Creating virtual environment .venv ..."
  python3 -m venv .venv
fi

echo "[2/3] Installing dependencies..."
.venv/bin/python -m pip install --upgrade pip -q
.venv/bin/pip install -q -r requirements.txt

echo "[3/3] Starting web app at http://localhost:8501 ..."
.venv/bin/streamlit run app.py --browser.gatherUsageStats false

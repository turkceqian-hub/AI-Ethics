@echo off
chcp 65001 >nul
echo ========================================================
echo   AI Taiwan Plant Identifier - Windows Auto Setup and Run
echo ========================================================

cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    echo [Error] Python 3.10+ not found! Please install Python from https://www.python.org/
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo [1/3] Creating virtual environment .venv ...
    python -m venv .venv
)

echo [2/3] Checking and installing dependencies (CPU PyTorch + Streamlit)...
.venv\Scripts\python.exe -m pip install --upgrade pip -q
.venv\Scripts\pip.exe install -q torch torchvision --index-url https://download.pytorch.org/whl/cpu
.venv\Scripts\pip.exe install -q streamlit Pillow numpy pandas requests scikit-learn matplotlib

echo [3/3] Starting web app at http://localhost:8501 ...
.venv\Scripts\streamlit.exe run app.py --browser.gatherUsageStats false
pause

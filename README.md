# 🌿 AI 台灣常見植物辨識與生態導覽系統

軟體工程學系期末專案 — **100% 本地離線雙模型推論（零雲端上傳、登山無訊號可用）**。

本系統結合 **PyTorch 深度學習遷移學習**（v2 `EfficientNet-B0` 物種分類＋`MobileNetV2` 葉片健康初檢雙模型）、**記憶體內自動剝除 EXIF / GPS 隱私保護**、**高風險有毒植物防誤判警示**，以及 **人工核對之台灣植物結構化知識庫**，已內附完整訓練模型權重，在任何電腦下載後皆可直接啟動使用。

---

## ✨ 專案核心特色
1. **台灣常見 8 種植物（含高風險有毒／可食易混淆對照組）**
   - 台灣欒樹、樟樹、榕樹、鳳凰木、九重葛、**🔴 姑婆芋（劇毒）**、**芋頭（可食對照）**、**🔴 咬人貓（焮毛劇痛）**
2. **純本地雙模型推論（無需 API Key、無網路也能跑）**
   - `models/species_efficientnet_b0_v2.pth`（15.6 MB）：v2 台灣 8 種植物分類模型（獨立測試集 243 張：**Top-1 `88.07%` / Top-3 `98.35%` / Macro F1 `88.02%`**，**咬人貓 Recall `100%`**、**姑婆芋 Recall `90.32%`**）
   - `models/health_mobilenetv2.pth`（8.7 MB）：葉片健康初檢二分類模型（測試集準確率 **`98.44%`** / Macro F1 `98.23%`）
3. **模型迭代優化對照（v1 → v2）**

| 實驗版本 | 模型架構與資料規模 | Top-1 準確率 | Top-3 準確率 | Macro F1 | 姑婆芋 Recall | 咬人貓 Recall |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **v1（初版）** | MobileNetV2（100 張/類，測試 121 張） | 66.94% | 91.74% | 67.75% | 81.25% | 73.33% |
| **v2（優化版）** | EfficientNet-B0（200 張/類＋兩階段微調＋TTA，測試 243 張） | **88.07%** (+21.1%) | **98.35%** (+6.6%) | **88.02%** (+20.3%) | **90.32%** | **100.00%** |

4. **落實 AI 倫理與隱私保護**
   - **自動去 EXIF/GPS**：接收照片後於記憶體即時剝除 GPS 定位與裝置資訊，不寫入硬碟、不外傳。
   - **有毒植物升級警示**：Top-3 候選中只要出現姑婆芋或咬人貓（即使排第 2、3 名），強制跳出紅色警告與分辨口訣。
   - **低信心拒答機制**：最高信心低於門檻（預設 `60%`）時提醒重拍，不硬給單一答案。
   - **資料授權透明稽核**：`data/dataset_licenses.csv` 逐筆記錄所有 iNaturalist CC 開放授權來源。

---

## 💻 在任何別台電腦一鍵安裝與啟動

> 事前需求：安裝 **Python 3.10～3.12**（[官網下載](https://www.python.org/downloads/)，Windows 安裝時記得勾選 **Add Python to PATH**）與 **Git**（或直接在 GitHub 頁面按 **Code → Download ZIP** 解壓縮）。

### Windows 電腦（最簡單：雙擊啟動）
1. 下載專案：
   ```powershell
   git clone https://github.com/turkceqian-hub/AI-Ethics.git
   cd AI-Ethics
   ```
2. **直接對資料夾內的 `setup_and_run_windows.bat` 點兩下**！
   *(腳本會自動建立 `.venv`、安裝輕量 CPU 版 PyTorch 與 Streamlit，裝完自動在瀏覽器打開 `http://localhost:8501`；第二次以後點兩下幾秒就開！)*

### macOS / Linux 電腦
```bash
git clone https://github.com/turkceqian-hub/AI-Ethics.git
cd AI-Ethics
chmod +x setup_and_run_mac_linux.sh
./setup_and_run_mac_linux.sh
```

### 手動啟動指令（熟悉終端機者）
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
streamlit run app.py
```

---

## 📁 專案目錄結構
```text
taiwan-plant-ai/
├── app.py                        # Streamlit 互動網頁主程式
├── setup_and_run_windows.bat     # Windows 跨電腦一鍵安裝與啟動腳本
├── setup_and_run_mac_linux.sh    # macOS / Linux 一鍵啟動腳本
├── models/
│   ├── species_efficientnet_b0_v2.pth  # v2 主模型：8 種台灣植物 EfficientNet-B0 (15.6 MB)
│   ├── species_mobilenetv2.pth         # v1 基準模型：MobileNetV2 (8.8 MB，供對照保留)
│   ├── species_classes.json            # 物種類別清單
│   └── health_mobilenetv2.pth          # 葉片健康初檢模型 (8.7 MB)
├── data/
│   ├── plants.json                     # 人工核對之台灣 8 種植物結構化知識庫
│   └── dataset_licenses.csv            # 1,600 筆 iNaturalist 開放授權稽核清冊
├── reports/                      # 混淆矩陣、訓練曲線、錯誤分析圖鑑與評估 JSON
├── src/                          # 核心模組 (privacy / predictor / safety / genai_guide)
├── scripts/                      # 資料下載、70/15/15 切分、本機訓練與評估腳本
├── notebooks/                    # Google Colab / Kaggle 免費 GPU 訓練筆記本
└── tests/                        # 核心單元測試 (test_core.py)
```

---

## ⚠️ 免責聲明
本系統僅供自然生態教育與初步觀察輔助使用，絕不可作為野外採食、醫療處置或專業農業病害確診之依據。

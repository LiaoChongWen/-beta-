# 作文批改 AI 系統

國中會考作文輔助工具。

## 🚀 功能特色

- **審題建議**：AI 分析作文題目，提供寫作方向
- **評分標準**：針對特定題目說明各級分表現
- **批閱作文**：自動評分並提供改進建議
- **生成範文**：AI 生成 6 級分示範作文
- **佳句重組**：優化句子表達

## 📁 支援格式

- **圖片**：JPG, JPEG, PNG
- **文件**：PDF（跨平台支援）
- **輸入**：文字輸入、圖片OCR、PDF OCR

## 💻 安裝說明

```bash
pip install -r requirements.txt
streamlit run app.py
```

## 📦 依賴套件

- `streamlit` - Web 介面框架
- `google-genai` - Google Gemini API
- `Pillow` - 圖片處理

## 🔧 設定

請使用以下任一方式提供 Gemini API Key，不要直接寫進程式碼：

### 方式 1：使用 Streamlit secrets
建立 `.streamlit/secrets.toml`：

```toml
GEMINI_API_KEY = "your-gemini-api-key"
```

### 方式 2：使用環境變數
```bash
export GEMINI_API_KEY="your-gemini-api-key"
```

之後執行：

```bash
streamlit run app.py
```

## 📖 使用方式

1. **第一步**：輸入作文題目（文字或上傳圖片/PDF）
2. **第二步**：選擇需要的功能
3. **批閱作文**：額外上傳學生作文（文字、圖片或PDF）

## ⚠️ 注意事項

- 本工具由 AI 自動生成，僅供教學參考
- AI 評分可能存在誤差，請以教師專業判斷為準
- 請勿將 AI 生成之範文直接作為學生作業繳交

## 🆘 常見問題

**Q: 顯示尚未設定 Gemini API Key？**
A: 請確認已設定 `GEMINI_API_KEY` 環境變數，或建立 `.streamlit/secrets.toml`

**Q: OCR 辨識不準確？**
A: 可在展開的辨識結果區域手動修改文字

**Q: Windows 上無法啟動？**
A: 確保 Python 版本 3.8 以上，並正確安裝所有依賴套件

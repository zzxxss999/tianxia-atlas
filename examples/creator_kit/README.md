# 歷史自媒體創作者工具包 v0.6.0（熱點古裝劇史實核查 + 豎屏 9:16 戰棋卡）

共享倉庫根目錄 `tools/geo_query.py` 與 `data/`（內置 0.15° 公開地形底圖），安裝 `requirements.txt`（`numpy`、`Pillow`）後即可 30 秒出圖。

## 許可協議
- **代碼**：MIT（`LICENSE-CODE-MIT`）
- **L0 敘事地理數據**：CC BY 4.0（`LICENSE-DATA-CC-BY-4.0`）

## 30 秒運行
```bash
pip install -r requirements.txt
python -B examples/creator_kit/drama_factcheck_card.py \
  --input examples/creator_kit/templates/sample_factcheck_chanyuan_1004.json \
  --out-dir examples/creator_kit/outputs
```

## 關於導出的 `.srt` 字幕檔
預設輸出的 `factcheck_*.srt`（0–13 秒）為**引文參考軌模板**，方便直接拖入剪映 / Premiere / 達芬奇套用原典文本；若作口播對口型字幕軌，請創作者依自身配音節奏微調時間軸。

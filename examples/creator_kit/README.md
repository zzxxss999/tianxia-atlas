# 歷史自媒體創作者工具包 v0.7.1（熱點古裝劇史實核查 + 豎屏 9:16 戰棋卡）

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

## 內置 5 套原典核查模板（宋 / 唐 / 明）
- `sample_factcheck_chanyuan_1004.json`：北宋 1004 澶淵之盟（《宋史·卷007》）
- `sample_factcheck_jingkang_1126.json`：北宋 1126 靖康元年太原防線（《宋史·卷023》）
- `sample_factcheck_anshi_755.json`：盛唐 755 安史之亂河隴抽調（《舊唐書·卷107》）
- `sample_factcheck_tumu_1449.json`：大明 1449 土木堡之變與京師南遷之爭（《明史·卷010》）
- `sample_factcheck_fushun_1618.json`：明末 1618 撫順之役與遼東對峙（《明史·卷021》）

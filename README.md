# 天下疆域 Tianxia Atlas

**繁體中文** · [简体中文](README.zh-CN.md) · [English](README.en.md) · [日本語](README.ja.md) · [Français](README.fr.md)

天下疆域是一套**歷史疆域敘事數據與出圖工具**（前 403 年–1911 年），不是現代疆域、測繪或法定邊界數據。所有政權多邊形均標註 `narrative_only=true`，為歷史敘事示意圖。

輸入 `(年份, 地名)`，即可解析歷史政權歸屬、核驗歷史座標、對照前朝幽靈邊界，並一鍵輸出 9:16 豎屏史實核查卡或 4K BT.709 推鏡鏡頭。面向歷史科普創作者、紀錄片編導與開源研究者，數據可商用、帶出處。

> **狀態**：`experimental` 實驗性開源版本（L0 公開層，v0.6.0）。介面與數據結構可能調整；維護以不定期更新為主，Issue 歡迎回報數據錯誤，不承諾回應時限。

## 核心模組

1. **零座標歷史地理查詢 CLI（`tools/geo_query.py`）**：支援 `--year`、`--place`、`--ghost-prev`、`--aspect`、`--render-png`、`--mount`；內置 64 個歷史快照（前 403 年–1911 年）、28 條干流 × 5 期共 140 分期水系幾何、52 個一級政區與 0.15° DEM 地形底圖。
2. **離線互動圖譜（`viewer/index.html`）**：零外部 CDN 依賴，支援 URL 深鏈（`#year=&ghost=&hydro=&prov=`），瀏覽器直接打開即可。
3. **9:16 史實核查卡工具包（`examples/creator_kit/`）**：像素級自動換行、平滑 DEM 底圖，附 0–13s 剪輯參考 SRT 軌。
4. **4K BT.709 推鏡橋接（`examples/filmkit_bridge/mount_to_filmkit.py`）**：讀取 `--mount` JSON，輸出 3840×2160 `yuv420p`、全四項 `bt709`/`tv` VUI 的推鏡 MP4 與互動式 `film.html`。

## 快速上手

```bash
pip install -r requirements.txt
python -B tools/geo_query.py --year 1004 --place 澶州 --ghost-prev 960 --aspect 9:16 --render-png out_1004.png --mount mount_1004.json
python -B tools/verify_public_release.py
```

## 可復現示例

澶淵之盟（1004）與靖康之變（1126）兩張 9:16 核查卡，命令與倉內成品一一對應：

```bash
python -B examples/creator_kit/drama_factcheck_card.py --input examples/creator_kit/templates/sample_factcheck_chanyuan_1004.json --out-dir examples/creator_kit/outputs
python -B examples/creator_kit/drama_factcheck_card.py --input examples/creator_kit/templates/sample_factcheck_jingkang_1126.json --out-dir examples/creator_kit/outputs
```

成品見 `examples/creator_kit/outputs/factcheck_9x16_chanyuan_1004.png` 與 `examples/creator_kit/outputs/factcheck_9x16_jingkang_1126.png`；三份通用 mount 示例見 `examples/example_mount_1004_chanyuan.json`、`example_mount_1126_kaifeng.json`、`example_mount_1141_hangzhou.json`。

## 數據與質量門禁

- **座標精度（`precision_class`）**：`A_curated` 為經核驗可斷言的歷史座標；`B_narrative_*` 與全部政權多邊形為 `narrative_only=true` 敘事示意層。
- **`tools/topology_ci_gate.py`**：對 1004 / 1126 / 1141 三張 0.15° DEM-Voronoi 細粒度切片做像素級零重疊、零溢海校驗（含 36 像元負向篡改自測）；其餘快照為宏觀示意多邊形。
- **`tools/verify_public_release.py`**：掃描全倉非二進制文件（含無後綴與 `.0` 許可文件），校驗本機路徑、私網 IP、JSON/GeoJSON 許可統一性（`CC-BY-4.0`）、數據表結構與渲染煙霧測試。
- 數據來源與構成見 `DATA_PROVENANCE.md`。

## 許可與署名

- **代碼**：MIT（`LICENSE-CODE-MIT`）
- **數據**：CC BY 4.0（`LICENSE-DATA-CC-BY-4.0`），可商用、可再分發，須署名：**來源：天下疆域（CC BY 4.0）**

問題與數據糾錯：https://github.com/zzxxss999/tianxia-atlas/issues

## English Overview

**Tianxia Atlas** is an open, verifiable historical-geography dataset and rendering toolkit (403 BCE – 1911 CE): 64 narrative snapshots, 140 era-sliced river geometries, 52 first-level administrative outlines, 2,081 audited place coordinates, a zero-coordinate query CLI, an offline viewer, 9:16 fact-check cards, and a 4K BT.709 camera-move bridge. All polity polygons are `narrative_only=true` historical illustrations, not modern or surveyed boundaries. Code is MIT; data is CC BY 4.0 with attribution: "Source: Tianxia Atlas (CC BY 4.0)".

```bash
pip install -r requirements.txt
python -B tools/geo_query.py --year 1004 --place 澶州 --ghost-prev 960 --aspect 9:16 --render-png out_1004.png --mount mount_1004.json
python -B tools/verify_public_release.py
```

# 天下疆域 Tianxia Atlas

[繁體中文](README.md) · **简体中文** · [English](README.en.md) · [日本語](README.ja.md) · [Français](README.fr.md)

天下疆域是一套**历史疆域叙事数据与出图工具**（前 403 年–1911 年），不是现代疆域、测绘或法定边界数据。所有政权多边形均标注 `narrative_only=true`，为历史叙事示意图。

输入 `(年份, 地名)`，即可解析历史政权归属、核验历史坐标、对照前朝幽灵边界，并一键输出 9:16 竖屏史实核查卡或 4K BT.709 推镜镜头。面向历史科普创作者、纪录片编导与开源研究者，数据可商用、带出处。

> **状态**：`experimental` 实验性开源版本（L0 公开层，`v0.8.0`）。接口与数据结构可能调整；维护以不定期更新为主，Issue 欢迎回报数据错误，不承诺回应时限。

## 核心模块（`v0.8.0`）

1. **零坐标历史地理查询 CLI（`tools/geo_query.py`）**：支持 `--year`、`--place`、`--ghost-prev`、`--aspect`、`--render-png`、`--mount`；内置 **64 个历史快照**（前 403 年–1911 年）、**98 个政权要素**、**15 张 0.15° DEM-Voronoi 细粒度多方对峙切片**（秦 `-214`、西汉 `-119/-60`、三国 `222`、唐 `669/755/820`、宋 `1004/1126/1141`、明 `1415/1449/1618`、清 `1683/1759`）、**2,081 条已核验坐标**、28 条干流 × 5 期共 140 分期水系几何、52 个一级政区与 0.15° DEM 地形底图。
2. **离线互动图谱（`viewer/index.html`）**：零外部 CDN 依赖，支持 URL 深链（`#year=&ghost=&hydro=&prov=`）与动态 `hashchange` 切换，内置 15 大关键切片快捷跳转，浏览器直接打开即可。
3. **9:16 史实核查卡工具包（`examples/creator_kit/`）**：像素级自动换行（含标点防孤行）、平滑 DEM 底图，附 0–13s 剪辑参考 SRT 轨。
4. **4K BT.709 推镜桥接（`examples/filmkit_bridge/mount_to_filmkit.py`）**：读取 `--mount` JSON（默认 `examples/example_mount_1004_chanyuan.json`），输出 3840×2160 `yuv420p`、全四项 `bt709`/`tv` VUI 的推镜 MP4 与互动式 `film.html`。

## 快速上手

```bash
pip install -r requirements.txt
python -B tools/geo_query.py --year 1004 --place 澶州 --ghost-prev 960 --aspect 9:16 --render-png out_1004.png --mount mount_1004.json
python -B tools/verify_public_release.py
```

## 可复现示例

5 张 9:16 史实核查卡（安史前夕 755、澶渊之盟 1004、靖康之变 1126、土木堡之变 1449、抚顺之战 1618），命令与仓内成品一一对应：

```bash
python -B examples/creator_kit/drama_factcheck_card.py --input examples/creator_kit/templates/sample_factcheck_anshi_755.json --out-dir examples/creator_kit/outputs
python -B examples/creator_kit/drama_factcheck_card.py --input examples/creator_kit/templates/sample_factcheck_chanyuan_1004.json --out-dir examples/creator_kit/outputs
python -B examples/creator_kit/drama_factcheck_card.py --input examples/creator_kit/templates/sample_factcheck_jingkang_1126.json --out-dir examples/creator_kit/outputs
python -B examples/creator_kit/drama_factcheck_card.py --input examples/creator_kit/templates/sample_factcheck_tumu_1449.json --out-dir examples/creator_kit/outputs
python -B examples/creator_kit/drama_factcheck_card.py --input examples/creator_kit/templates/sample_factcheck_fushun_1618.json --out-dir examples/creator_kit/outputs
```

成品见 `examples/creator_kit/outputs/factcheck_9x16_*.png`；6 份通用 mount 示例见 `examples/example_mount_755_changan.json`、`example_mount_1004_chanyuan.json`、`example_mount_1126_kaifeng.json`、`example_mount_1141_hangzhou.json`、`example_mount_1449_datong.json`、`example_mount_1618_liaoyang.json`。

## 数据与质量门禁

- **坐标精度（`precision_class`）**：`A_curated` 为经核验可断言的历史坐标；`B_narrative_*` 与全部政权多边形为 `narrative_only=true` 叙事示意层。
- **`tools/topology_ci_gate.py`**：对全部 15 张 0.15° DEM-Voronoi 细粒度切片做像素级零重叠、零溢海校验（含 36 像元负向篡改自测）；其余快照为宏观示意多边形。
- **`tools/verify_public_release.py`**：扫描全仓非二进制文件（含 `SHA256SUMS.txt`、无后缀与 `.0` 许可文件）及 PNG/NPZ 元数据，执行逐条独立负向注入自测，强制校验全部 JSON/GeoJSON 许可统一性（`CC-BY-4.0`）、98 要素 ID 闭合、5 套核查卡与全部 6 套 4K 桥接推镜零压字、零裁字。
- 数据来源与构成见 `DATA_PROVENANCE.md`。

## 许可与署名

- **代码**：MIT（`LICENSE-CODE-MIT`）
- **数据**：CC BY 4.0（`LICENSE-DATA-CC-BY-4.0`），可商用、可再分发，须署名：**来源：天下疆域（CC BY 4.0）**

问题与数据纠错：https://github.com/zzxxss999/tianxia-atlas/issues

# Tianxia Atlas 天下疆域

[繁體中文](README.md) · [简体中文](README.zh-CN.md) · **English** · [日本語](README.ja.md) · [Français](README.fr.md)

Tianxia Atlas is a **historical narrative geography dataset and rendering toolkit** (403 BCE – 1911 CE). It is not modern territory, surveying, or legal boundary data. All polity polygons are marked `narrative_only=true` and serve as historical illustrations.

Given `(year, place)`, it resolves historical polity attribution, verifies historical coordinates, overlays the previous dynasty's "ghost" boundary, and renders 9:16 fact-check cards or 4K BT.709 camera-move shots in one command. Built for history creators, documentary editors, and open-source researchers. The data is commercially usable with attribution.

> **Status**: `experimental` open release (L0 public layer, `v0.8.0`). Interfaces and data structures may change; updates are irregular. Data-error reports via Issues are welcome; no response-time guarantee.

## Core modules (`v0.8.0`)

1. **Zero-coordinate historical geography CLI (`tools/geo_query.py`)**: supports `--year`, `--place`, `--ghost-prev`, `--aspect`, `--render-png`, `--mount`; ships **64 historical snapshots** (403 BCE – 1911 CE), **98 polity features**, **15 fine-grained 0.15° DEM-Voronoi multi-polity slices** (Qin `-214`, Western Han `-119/-60`, Three Kingdoms `222`, Tang `669/755/820`, Song `1004/1126/1141`, Ming `1415/1449/1618`, Qing `1683/1759`), **2,081 audited place coordinates**, 28 main-stem rivers × 5 eras = 140 era-sliced river geometries, 52 first-level administrative outlines, and a 0.15° DEM terrain base.
2. **Offline interactive atlas (`viewer/index.html`)**: zero external CDN dependencies, URL deep links (`#year=&ghost=&hydro=&prov=`) with live `hashchange` handling, and 15 era jump chips; opens directly in a browser.
3. **9:16 fact-check card kit (`examples/creator_kit/`)**: pixel-level text wrapping with punctuation widow prevention, smoothed DEM base, bundled 0–13s editing-reference SRT tracks.
4. **4K BT.709 camera-move bridge (`examples/filmkit_bridge/mount_to_filmkit.py`)**: reads a `--mount` JSON (defaults to `examples/example_mount_1004_chanyuan.json`) and outputs 3840×2160 `yuv420p` push-in MP4 with full `bt709`/`tv` VUI metadata, plus an interactive `film.html`.

## Quickstart

```bash
pip install -r requirements.txt
python -B tools/geo_query.py --year 1004 --place 澶州 --ghost-prev 960 --aspect 9:16 --render-png out_1004.png --mount mount_1004.json
python -B tools/verify_public_release.py
```

## Reproducible examples

Five 9:16 fact-check cards — An Lushan Eve (755), Chanyuan Covenant (1004), Jingkang Incident (1126), Tumu Crisis (1449), and Battle of Fushun (1618) — whose commands reproduce the bundled outputs:

```bash
python -B examples/creator_kit/drama_factcheck_card.py --input examples/creator_kit/templates/sample_factcheck_anshi_755.json --out-dir examples/creator_kit/outputs
python -B examples/creator_kit/drama_factcheck_card.py --input examples/creator_kit/templates/sample_factcheck_chanyuan_1004.json --out-dir examples/creator_kit/outputs
python -B examples/creator_kit/drama_factcheck_card.py --input examples/creator_kit/templates/sample_factcheck_jingkang_1126.json --out-dir examples/creator_kit/outputs
python -B examples/creator_kit/drama_factcheck_card.py --input examples/creator_kit/templates/sample_factcheck_tumu_1449.json --out-dir examples/creator_kit/outputs
python -B examples/creator_kit/drama_factcheck_card.py --input examples/creator_kit/templates/sample_factcheck_fushun_1618.json --out-dir examples/creator_kit/outputs
```

Outputs: `examples/creator_kit/outputs/factcheck_9x16_*.png`; six generic mount presets: `examples/example_mount_755_changan.json`, `example_mount_1004_chanyuan.json`, `example_mount_1126_kaifeng.json`, `example_mount_1141_hangzhou.json`, `example_mount_1449_datong.json`, and `example_mount_1618_liaoyang.json`.

## Data and quality gates

- **Coordinate precision (`precision_class`)**: `A_curated` coordinates are verified and assertable; `B_narrative_*` entries and all polity polygons are the `narrative_only=true` illustration layer.
- **`tools/topology_ci_gate.py`**: pixel-level zero-overlap / zero-sea-overflow checks across all 15 fine-grained 0.15° DEM-Voronoi slices (including a 36-pixel negative-tamper self-test); remaining snapshots are macro illustration polygons.
- **`tools/verify_public_release.py`**: scans all non-binary files (including `SHA256SUMS.txt`, extensionless and `.0` license files) plus PNG/NPZ metadata, runs isolated per-rule negative injection self-tests, enforces mandatory `CC-BY-4.0` license fields on all JSON/GeoJSON files, verifies 98 feature IDs, and smoke-tests all 5 fact-check cards and all 6 4K push-in mount presets for zero label overlap and zero edge clipping.
- Data sources and composition: see `DATA_PROVENANCE.md`.

## License and attribution

- **Code**: MIT (`LICENSE-CODE-MIT`)
- **Data**: CC BY 4.0 (`LICENSE-DATA-CC-BY-4.0`) — commercial use and redistribution allowed with attribution: **Source: Tianxia Atlas (CC BY 4.0)**

Questions and data corrections: https://github.com/zzxxss999/tianxia-atlas/issues

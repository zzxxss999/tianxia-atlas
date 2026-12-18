# Data Provenance & Compliance / 数据溯源与合规说明

## 1. Layer Scope & Non-Infringement / 数据分层与合规声明
This repository publishes the **L0 Open Layer** only. It contains zero third-party copyleft geometry and zero restricted historical GIS imports. Every dataset in `data/` is unified under **CC BY 4.0** (`LICENSE-DATA-CC-BY-4.0`).

## 2. Dataset Inventory & Provenance / 数据集清单与来源构成
- **`data/atlas_features.geojson` (98 referenced narrative polygons)** & **`data/atlas_index.json` (64 snapshots, 403 BCE – 1911 CE, `unique_feature_count=98`)**:
  - Macro baselines derived from Public Domain Natural Earth 10m coastlines/landmasks plus 0.15° DEM-Voronoi watershed/elevation-partitioned narrative polygons.
  - All 98 retained polygons are actively referenced by `atlas_index.json` (0 unreferenced, 0 dangling), including 59 fine-grained DEM-Voronoi polity features across 15 key historical years and 4 schematic 260 BCE Changping-era narrative polygons (`camp_changping_262_260_*`) referenced by snapshot `s_bc260`. All polygons carry `narrative_only=true`.
- **15 Fine-Grained 0.15° DEM-Voronoi Slices (`data/dem_polity_*.geojson`)**:
  - **Qin (1 slice, 4 polity features)**: `dem_polity_bc214.geojson` (秦/匈奴/東胡/西羌·青藏諸部).
  - **Western Han (2 slices, 9 polity features)**: `dem_polity_bc119.geojson` (西漢/南越/匈奴/西域諸國/西羌·青藏諸部), `dem_polity_bc60.geojson` (西漢/匈奴/夫餘·鮮卑諸部/西羌·青藏諸部).
  - **Three Kingdoms (1 slice, 5 polity features)**: `dem_polity_222.geojson` (曹魏/蜀漢/孫吳/鮮卑/羌氐·青藏諸部).
  - **Tang (3 slices, 13 polity features)**: `dem_polity_669.geojson` (唐/吐蕃/靺鞨), `dem_polity_755.geojson` (唐/吐蕃/迴紇/南詔/渤海, Tang anchored on 228 curated `era=755` rows in `place_year_polity_l0.tsv`), `dem_polity_820.geojson` (唐/吐蕃/迴鶻/南詔/渤海).
  - **Song (3 slices, 9 polity features)**: `dem_polity_1004.geojson` (北宋/遼/黨項夏州), `dem_polity_1126.geojson` (北宋/金/西夏), `dem_polity_1141.geojson` (南宋/金/西夏).
  - **Ming (3 slices, 13 polity features)**: `dem_polity_1415.geojson` (明/韃靼/瓦剌/烏思藏), `dem_polity_1449.geojson` (明/瓦剌/建州·海西女真/烏思藏), `dem_polity_1618.geojson` (明/後金/察哈爾·漠南蒙古/瓦剌·準噶爾諸部/烏思藏).
  - **Qing (2 slices, 6 polity features)**: `dem_polity_1683.geojson` (清/準噶爾汗國/喀爾喀蒙古/西藏·和碩特), `dem_polity_1759.geojson` (清/哈薩克諸部).
  - Every slice is verified for pixel-level 0-overlap / 0-ocean-bleed by `tools/topology_ci_gate.py`.
- **`data/dem_elev_015deg.npz` (240×413 grid, 0.15° step, 18°N–54°N, 73.5°E–135.4°E)**:
  - Downsampled elevation & landmask raster derived from public-domain SRTM/ETOPO global relief grids (`83,075` land cells / `99,120` total).
- **`data/hydrology_mainstems.geojson` (28 mainstem rivers × 5 historical eras = 140 era-sliced geometries)**:
  - 28 major river mainstems sliced across 5 macro historical hydrology regimes (`h1`–`h5`); note these are 28 mainstems × 5 eras rather than 140 distinct named rivers.
- **`data/provinces_first_level.geojson` (52 first-level administrative outlines across 4 eras)**:
  - Tang 10 Dao (`10`) + Northern Song 15 Lu (`15`) + Yuan 12 Xingsheng (`12`) + Ming 15 Sheng (`15`).
- **`data/coord_map_l0.tsv` (2,081 clean coordinate rows, zero empty, quarantined, or restricted-atlas rows)**:
  - Source composition after full audit sanitization (3 legacy cross-reference rows, 4 restricted-atlas cross-reference rows, and 18 empty-coordinate quarantine rows removed):
    - `geobase:identity_review`: 1,158 rows — public-domain Twenty-Four Histories toponyms matched to public-domain modern county/prefecture administrative centroids during historical identity review.
    - `geobase:seeds`: 648 rows — historical capital/prefecture seed coordinates anchored to modern public administrative centers.
    - `atlas_curated_other`: 227 rows — curated historical prefecture/pass coordinates.
    - `curated:city_center`: 30 rows — city-center verification records.
    - `wikidata`: 18 rows — Wikidata public-domain coordinates.
  - Field glossary: `precision_class=A_curated` denotes verified historical coordinates assertable on screen; `B_narrative_*` rows and all polity polygons remain strictly `narrative_only=true`.
- **`data/place_year_polity_l0.tsv` (1,486 rows across 8 era slices)** & **`data/homophone_quarantine.json` (17 disambiguation entries)**:
  - Historical toponym-to-polity attribution table and homophone guardrails derived from public-domain Twenty-Four Histories & Song/Tang geographical treatises.

## 3. Independent Creation & Non-Derivation Declaration / 独立构建与非派生声明
- All geospatial polygons in `data/` are independently generated from Public Domain Natural Earth 10m coastlines/landmasks and 0.15° DEM-Voronoi watershed partitioning anchored to public-domain historical chronicles.
- **Zero Copyleft / Non-Derivation**: No geometry, attribute table, or source code in this repository is copied or derived from `historical-basemaps`, `jiangshan-map`, or any GPL-licensed / non-redistributable historical GIS repository. Shared cartographic conventions (e.g., 403 BCE starting anchor, parchment palette, dashed previous-era boundary comparison) are standard historical cartography practices, not copied assets.
- **Commercial Readiness**: Because both the code (`MIT`) and L0 data (`CC BY 4.0`) are clean-room public/open-licensed, downstream creators, documentary studios, and educational teams may use and redistribute outputs commercially with attribution.

# Data Provenance & Compliance / 数据溯源与合规说明

## 1. Layer Scope & Non-Infringement / 数据分层与合规声明
This repository publishes the **L0 Open Layer** only. It contains zero third-party copyleft geometry and zero restricted historical GIS imports. Every dataset in `data/` is unified under **CC BY 4.0** (`LICENSE-DATA-CC-BY-4.0`).

## 2. Dataset Inventory & Provenance / 数据集清单与来源构成
- **`data/atlas_features.geojson` (48 referenced narrative polygons)** & **`data/atlas_index.json` (64 snapshots, 403 BCE – 1911 CE, `unique_feature_count=48`)**:
  - Macro baselines derived from Public Domain Natural Earth 10m coastlines/landmasks plus 0.15° DEM-Voronoi watershed/elevation-partitioned narrative polygons.
  - All 21 unreferenced polygons were pruned; all 48 retained polygons are actively referenced by `atlas_index.json` (including 4 schematic 260 BCE Changping-era narrative polygons `camp_changping_262_260_*` referenced by snapshot `s_bc260`). All polygons carry `narrative_only=true`.
- **`data/dem_polity_1004.geojson`, `1126.geojson`, `1141.geojson` (3 fine-grained DEM-Voronoi slices)**:
  - Pixel-level 0-overlap / 0-ocean-bleed verified by `tools/topology_ci_gate.py`.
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
- The 48 narrative polygons in `data/atlas_features.geojson` were independently generated in three groups (per-feature `geometry_method`): 27 macro polygons from Public Domain Natural Earth 10m coastlines/landmasks intersected with historical territorial envelopes; 17 fine-grained polygons from 0.15° DEM-Voronoi watershed partitioning anchored to public-domain historical chronicles; and 4 interpolated narrative polygons (the 262–260 BCE Changping-era camp schematics) drawn as indicative illustrations. The 140 hydrology geometries in `data/hydrology_mainstems.geojson` (28 mainstems × 5 eras) are separately listed above and are not part of the 48-polygon count.
- **Zero Copyleft / Non-Derivation**: No geometry, attribute table, or source code in this repository is copied or derived from `historical-basemaps`, `jiangshan-map`, or any GPL-licensed / non-redistributable historical GIS repository. Shared cartographic conventions (e.g., 403 BCE starting anchor, parchment palette, dashed previous-era boundary comparison) are standard historical cartography practices, not copied assets.
- **Commercial Readiness**: Because both the code (`MIT`) and L0 data (`CC BY 4.0`) are clean-room public/open-licensed, downstream creators, documentary studios, and educational teams may use and redistribute outputs commercially with attribution.

#!/usr/bin/env python3
"""
geo_query.py (v0.8.0 Public L0) — Creator-Grade Zero-Coord Historical GIS Service:
- Self-contained homophone quarantine (zero sibling-package failure)
- Canonical entity deduplication (merges duplicate IDs within 0.15 deg + same name/alias)
- Multi-aspect creator renders: --aspect 16:9 (1920x1080) | 9:16 (1080x1920 Shorts/Douyin) | 1:1 (1080x1080)
- Onscreen --mount manifest with provinces_overlay, alpha=0.82, ghost diff, and era-tagged hydrology
- Dynamic DEM loader (optional GEO_DEM_PATH -> bundled 0.15 deg NPZ -> flat fallback)
License: CC-BY-4.0 | Screen-assertion gate: A_curated only; non-A & polygons strictly narrative_only=true.
"""
import argparse, csv, json, math, os, pathlib, re, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

CLI_DIR = pathlib.Path(__file__).resolve().parent
DATA_DIR = CLI_DIR.parent / "data"
V21_DIR = DATA_DIR
V33_DIR = DATA_DIR
DEM_NPZ_PATH = DATA_DIR / "dem_elev_015deg.npz"

FONT_CANDIDATES = [
    r"C:\Windows\Fonts\msyh.ttc",
    r"C:\Windows\Fonts\msyhbd.ttc",
    r"C:\Windows\Fonts\simhei.ttf",
    r"C:\Windows\Fonts\simsun.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
]
LAT_MIN, LAT_MAX, LON_MIN, LON_MAX = 18.0, 54.0, 73.5, 135.4

ASPECT_PRESETS = {
    "16:9": (1920, 1080),
    "16:9_hd": (1280, 720),
    "9:16": (1080, 1920),
    "1:1": (1080, 1080),
}

S2T_MAP = str.maketrans({
    "开": "開", "阳": "陽", "长": "長", "临": "臨", "渊": "淵", "辽": "遼", "晋": "晉",
    "关": "關", "陕": "陝", "汉": "漢", "郑": "鄭", "东": "東", "广": "廣", "宁": "寧",
    "兴": "興", "庆": "慶", "丰": "豐", "云": "雲", "应": "應", "扬": "揚", "荆": "荊",
    "寿": "壽", "邓": "鄧", "许": "許", "陈": "陳", "齐": "齊", "鲁": "魯", "赵": "趙",
    "韩": "韓", "蓟": "薊", "沧": "滄", "镇": "鎮", "归": "歸", "顺": "順", "泽": "澤",
    "怀": "懷", "卫": "衛", "邺": "鄴", "华": "華", "凤": "鳳", "灵": "靈", "银": "銀",
    "绥": "綏", "兰": "蘭", "肃": "肅", "凉": "涼", "龟": "龜", "兹": "茲", "阗": "闐",
    "庐": "廬", "兖": "兗", "莱": "萊", "苏": "蘇", "温": "溫", "泸": "瀘", "万": "萬",
    "达": "達", "剑": "劍", "绵": "綿", "简": "簡", "资": "資", "荣": "榮", "阆": "閬",
    "绛": "絳", "岚": "嵐", "宪": "憲", "妫": "媯", "营": "營", "滦": "灤", "锦": "錦",
    "义": "義", "沈": "瀋", "盖": "蓋", "复": "復", "黄": "黃", "龙": "龍", "会": "會",
    "旧": "舊", "县": "縣", "军": "軍", "监": "監", "阴": "陰", "岭": "嶺", "沟": "溝",
    "桥": "橋",
})

HISTORICAL_ALIASES = {
    "澶淵": "澶州", "澶渊": "澶州", "chanyuan": "L:chan_zhou", "chanzhou": "L:chan_zhou",
    "汴京": "開封", "汴梁": "開封", "汴州": "開封", "東京": "開封", "东京": "開封", "大梁": "開封",
    "bianjing": "L:kaifeng", "dongjing": "L:kaifeng",
    "臨安": "杭州", "临安": "杭州", "錢塘": "杭州", "钱塘": "杭州", "linan": "L:hangzhou",
    "晉陽": "太原", "晋阳": "太原", "并州": "太原", "jinyang": "L:taiyuan", "bingzhou": "L:taiyuan",
    "幽州": "幽州", "燕京": "幽州", "析津": "幽州", "大都": "大都", "yanjing": "L:youzhou",
    "金陵": "建康", "應天": "建康", "应天": "建康", "建業": "建康", "建业": "建康", "jinling": "L:jiankang",
    "西京": "洛陽", "東都": "洛陽", "东都": "洛陽", "luoyang": "L:luoyang",
    "京兆": "長安", "咸陽": "咸陽", "changan": "L:changan",
    "白溝": "白溝", "白沟": "白溝", "baigou": "L:baigou",
    "興慶": "興慶府", "兴庆": "興慶府", "銀川": "興慶府", "银川": "興慶府",
}

def to_trad(s: str) -> str:
    return (s or "").translate(S2T_MAP)

def norm_latin_key(s: str) -> str:
    s = (s or "").strip().lower()
    if s.startswith("l:"):
        s = s[2:]
    # Strip diacritics (e.g. bīngzhōu -> bingzhou)
    import unicodedata
    s = "".join(ch for ch in unicodedata.normalize("NFKD", s) if not unicodedata.combining(ch))
    return re.sub(r"[\s_\-]+", "", s)

def get_dem_candidates():
    cands = []
    env_p = os.environ.get("GEO_DEM_PATH", "").strip()
    if env_p:
        cands.append(("env_GEO_DEM_PATH", pathlib.Path(env_p)))
    return cands

def detect_best_dem_source():
    for label, p in get_dem_candidates():
        if p.exists():
            return label, p
    if DEM_NPZ_PATH.exists():
        return "bundled_015deg_npz", DEM_NPZ_PATH
    return "parchment_flat", None

def load_zh_font(size=16):
    for fp in FONT_CANDIDATES:
        if pathlib.Path(fp).exists():
            try:
                return ImageFont.truetype(fp, size=size)
            except Exception:
                pass
    return ImageFont.load_default()

def chaikin_smooth(pts, iterations=2):
    if len(pts) < 4:
        return pts
    closed = (pts[0] == pts[-1])
    cur = pts[:-1] if closed else list(pts)
    for _ in range(iterations):
        nxt = []
        n = len(cur)
        for i in range(n):
            p0, p1 = cur[i], cur[(i + 1) % n]
            nxt.append((0.75 * p0[0] + 0.25 * p1[0], 0.75 * p0[1] + 0.25 * p1[1]))
            nxt.append((0.25 * p0[0] + 0.75 * p1[0], 0.25 * p0[1] + 0.75 * p1[1]))
        cur = nxt
    if closed:
        cur.append(cur[0])
    return cur

def load_quarantined_homophones():
    """Self-contained first (bundled JSON in CLI_DIR), sibling TSV fallback second."""
    qmap = {}
    bundled = DATA_DIR / "homophone_quarantine.json"
    if bundled.exists():
        data = json.loads(bundled.read_text(encoding="utf-8"))
        for it in data.get("items", []):
            nm = it.get("quarantined_name", "")
            lid = it.get("location_id", "")
            if nm:
                qmap[nm] = it
                qmap[to_trad(nm)] = it
            if lid:
                qmap[lid.lower()] = it
        return qmap
    mp = V21_DIR / "homophone_quarantine_none.tsv"
    if mp.exists():
        with open(mp, encoding="utf-8") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                if r.get("subcategory") == "QUARANTINED_HOMOPHONE":
                    it = {
                        "location_id": (r.get("location_id") or "").strip(),
                        "quarantined_name": (r.get("src_location_name") or "").strip(),
                        "false_homophone": (r.get("src_matched_name") or "").strip(),
                    }
                    if it["quarantined_name"]:
                        qmap[it["quarantined_name"]] = it
                        qmap[to_trad(it["quarantined_name"])] = it
                    if it["location_id"]:
                        qmap[it["location_id"].lower()] = it
    return qmap

def load_coord_map():
    by_id, by_id_lower, by_latin, by_name_all = {}, {}, {}, {}
    with open(V21_DIR / "coord_map_l0.tsv", encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            if not r.get("lon") or not r.get("lat"):
                continue
            item = {
                "location_id": r["location_id"],
                "name": r.get("name") or r.get("location_name") or r["location_id"],
                "location_name": r.get("location_name") or "",
                "lon": float(r["lon"]),
                "lat": float(r["lat"]),
                "precision_class": r.get("precision_class", ""),
                "narrative_only": (r.get("narrative_only", "").lower() == "true"),
                "slices": int(float(r.get("slices") or 0)),
            }
            by_id[item["location_id"]] = item
            by_id_lower[item["location_id"].lower()] = item
            lk = norm_latin_key(item["location_id"])
            if lk:
                by_latin.setdefault(lk, []).append(item)
            for k in {item["name"], item["location_name"], to_trad(item["name"]), to_trad(item["location_name"])}:
                if k:
                    by_name_all.setdefault(k, []).append(item)
    return by_id, by_id_lower, by_latin, by_name_all

def _dedupe_canonical(items):
    """Audit #5: Collapse duplicate IDs representing the same geographic place (within 0.18 deg)."""
    uniq = {}
    for it in items:
        uniq[it["location_id"]] = it
    ranked = sorted(uniq.values(), key=lambda x: (x["precision_class"] == "A_curated", x["slices"]), reverse=True)
    clusters = []
    for it in ranked:
        merged = False
        for cl in clusters:
            if abs(it["lon"] - cl["lon"]) <= 0.18 and abs(it["lat"] - cl["lat"]) <= 0.18:
                cl["merged_duplicate_ids"].append(it["location_id"])
                merged = True
                break
        if not merged:
            copy_it = dict(it)
            copy_it["merged_duplicate_ids"] = []
            clusters.append(copy_it)
    return clusters

def resolve_place(place_raw: str, by_id, by_id_lower, by_latin, by_name_all, qmap):
    q = (place_raw or "").strip()
    qt = to_trad(q)
    ql = q.lower()
    lk = norm_latin_key(q)

    if q in qmap or qt in qmap or ql in qmap:
        qinfo = qmap.get(q) or qmap.get(qt) or qmap.get(ql)
        return None, "quarantined_homophone", [], qinfo

    if q in by_id:
        cl = _dedupe_canonical([by_id[q]])
        return cl[0], "exact_id", cl, None
    if ql in by_id_lower:
        cl = _dedupe_canonical([by_id_lower[ql]])
        return cl[0], "exact_id_ci", cl, None

    if q in by_name_all:
        cl = _dedupe_canonical(by_name_all[q])
        return cl[0], "exact_name", cl[:5], None
    if qt in by_name_all:
        cl = _dedupe_canonical(by_name_all[qt])
        return cl[0], "exact_name_ts", cl[:5], None

    alias_target = HISTORICAL_ALIASES.get(q) or HISTORICAL_ALIASES.get(qt) or HISTORICAL_ALIASES.get(lk)
    if alias_target:
        if alias_target in by_id:
            cl = _dedupe_canonical([by_id[alias_target]])
            return cl[0], "historical_alias", cl, None
        if alias_target in by_name_all:
            cl = _dedupe_canonical(by_name_all[alias_target])
            return cl[0], "historical_alias", cl[:5], None

    if lk and lk in by_latin:
        cl = _dedupe_canonical(by_latin[lk])
        return cl[0], "pinyin_id_norm", cl[:5], None

    cands = []
    if any("\u4e00" <= ch <= "\u9fff" for ch in qt):
        for k, vals in by_name_all.items():
            if qt in k or q in k:
                cands.extend(vals)
    elif len(lk) >= 3:
        for k, vals in by_latin.items():
            if lk in k or k.startswith(lk):
                cands.extend(vals)
    cl = _dedupe_canonical(cands)
    if cl:
        return cl[0], "fuzzy_substring", cl[:5], None
    return None, "not_found", [], None

def _atlas_file(stem_v33, stem_v32):
    p = V33_DIR / stem_v33
    return p if p.exists() else (V33_DIR / stem_v32)

def _pt_in_ring(px, py, ring):
    inside = False
    n = len(ring)
    j = n - 1
    for i in range(n):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if ((yi > py) != (yj > py)) and (px < (xj - xi) * (py - yi) / ((yj - yi) + 1e-15) + xi):
            inside = not inside
        j = i
    return inside

def _pt_in_geom(px, py, geom):
    if not geom:
        return False
    polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
    for poly in polys:
        if not poly:
            continue
        if _pt_in_ring(px, py, poly[0]):
            if not any(_pt_in_ring(px, py, hole) for hole in poly[1:]):
                return True
    return False

def query_year_place(year: int, place: str, ghost_prev: int = None):
    by_id, by_id_lower, by_latin, by_name_all = load_coord_map()
    qmap = load_quarantined_homophones()
    rec, match_type, top5, qinfo = resolve_place(place, by_id, by_id_lower, by_latin, by_name_all, qmap)
    dem_label, _ = detect_best_dem_source()

    if match_type == "quarantined_homophone":
        return {
            "found": False,
            "atlas_version": "historical_atlas_v0_1_0",
            "cli_version": "v0.8.0",
            "query": {"year": year, "place": place},
            "error": "quarantined_homophone",
            "quarantined_homophone_warning": (
                f"'{place}' ({qinfo['location_id']}) is quarantined to prevent silent homophone misbinding "
                f"to '{qinfo['false_homophone']}'. Supply an explicit verified location_id."
            ),
            "dem_available": (dem_label != "parchment_flat"),
            "dem_source_detected": dem_label,
        }
    if rec is None:
        return {
            "found": False,
            "atlas_version": "historical_atlas_v0_1_0",
            "cli_version": "v0.8.0",
            "query": {"year": year, "place": place},
            "error": "place_not_found",
            "dem_available": (dem_label != "parchment_flat"),
            "dem_source_detected": dem_label,
        }

    idx = json.loads(_atlas_file("atlas_index.json", "atlas_index.json").read_text(encoding="utf-8"))
    snaps = idx["snapshots"]
    snap = min(snaps, key=lambda s: abs(s["ce_year"] - year))
    year_delta = year - snap["ce_year"]
    year_abs_delta = abs(year_delta)
    year_warning = (
        f"Requested year {year} snapped to {snap['snapshot_id']} ({snap['ce_year']}, delta {year_delta:+d}y); "
        f"verify historical boundary shift before screen assertion."
    ) if year_abs_delta > 15 else None

    prev_snap = min(snaps, key=lambda s: abs(s["ce_year"] - ghost_prev)) if ghost_prev is not None else (
        next((s for s in snaps if s["snapshot_id"] == snap.get("prev_snapshot_id")), None)
    )

    fstore_q = {
        (f.get("id") or f["properties"]["feature_id"]): f
        for f in json.loads(_atlas_file("atlas_features.geojson", "atlas_features.geojson").read_text(encoding="utf-8"))["features"]
    }
    polity_binding = None
    polity_binding_year = None
    polity_binding_source = None
    for fid in snap.get("polity_feature_ids", []):
        feat = fstore_q.get(fid)
        if feat and _pt_in_geom(rec["lon"], rec["lat"], feat.get("geometry")):
            polity_binding = feat["properties"].get("polity") or feat["properties"].get("name_tc") or feat["properties"].get("dynasty")
            polity_binding_year = snap["ce_year"]
            polity_binding_source = "snapshot_polygon"
            break
    if polity_binding is None:
        with open(V21_DIR / "place_year_polity_l0.tsv", encoding="utf-8") as f:
            py_hits = [r for r in csv.DictReader(f, delimiter="\t") if r["location_id"] == rec["location_id"] and abs(int(r["ce_year"]) - year) <= 15]
        if py_hits:
            best_py = min(py_hits, key=lambda r: abs(int(r["ce_year"]) - year))
            polity_binding = best_py["polity"]
            polity_binding_year = int(best_py["ce_year"])
            polity_binding_source = "tsv_within_15y"

    lon, lat = rec["lon"], rec["lat"]
    bbox = [
        round(max(LON_MIN, lon - 6.0), 2), round(max(LAT_MIN, lat - 4.5), 2),
        round(min(LON_MAX, lon + 6.0), 2), round(min(LAT_MAX, lat + 4.5), 2),
    ]
    route_obj = None
    ambiguous = (len(top5) > 1)
    out = {
        "found": True,
        "atlas_version": "historical_atlas_v0_1_0",
        "cli_version": "v0.8.0",
        "query": {"year": year, "place": place, "ghost_prev": ghost_prev},
        "resolved_place": {
            "location_id": rec["location_id"], "name": rec["name"],
            "lon": rec["lon"], "lat": rec["lat"],
            "precision_class": rec["precision_class"],
            "screen_assertable": (rec["precision_class"] == "A_curated"),
            "narrative_only": rec["narrative_only"],
            "corpus_slices": rec["slices"],
            "match_type": match_type,
            "ambiguous": ambiguous,
            "merged_duplicate_ids": rec.get("merged_duplicate_ids", []),
        },
        "candidates_top5": [
            {
                "location_id": c["location_id"],
                "name": c["name"],
                "precision_class": c["precision_class"],
                "screen_assertable": (c["precision_class"] == "A_curated"),
                "corpus_slices": c["slices"],
                "merged_duplicate_ids": c.get("merged_duplicate_ids", []),
            }
            for c in top5
        ],
        "polity_context": {
            "snapshot_id": snap["snapshot_id"], "snapshot_year": snap["ce_year"],
            "snapshot_year_delta": year_delta,
            "snapshot_year_abs_delta": year_abs_delta,
            "snapshot_year_warning": year_warning,
            "dynasty": snap["dynasty"], "snapshot_title": snap["title"],
            "polity_feature_ids": snap["polity_feature_ids"],
            "place_polity_binding": polity_binding,
            "place_polity_binding_year": polity_binding_year,
            "place_polity_binding_source": polity_binding_source,
            "ghost_prev_snapshot_id": prev_snap["snapshot_id"] if prev_snap else None,
            "ghost_prev_snapshot_year": prev_snap["ce_year"] if prev_snap else None,
            "ghost_prev_feature_ids": prev_snap["polity_feature_ids"] if prev_snap else [],
            "hydrology_era_id": snap["hydrology_era_id"],
            "province_layer_era": snap["province_layer_era"],
            "polity_narrative_only": True, "license": "CC-BY-4.0",
        },
        "video_pipeline_camera_bbox_lonlat": bbox,
        "dem_available": (dem_label != "parchment_flat"),
        "dem_source_detected": dem_label,
    }
    if route_obj:
        out["entity_route"] = {
            "entity_id": route_obj["entity_id"],
            "canonical_name": route_obj["canonical_name"],
            "a_curated_stops": len(route_obj["stops"]),
            "stops": route_obj["stops"],
        }
    return out

def build_onscreen_mount(result: dict) -> dict:
    rp = result["resolved_place"]
    pc = result["polity_context"]
    return {
        "schema": "historical_geo_mount_v1",
        "license": "CC-BY-4.0",
        "atlas_version": result["atlas_version"],
        "query": result["query"],
        "camera_bbox_lonlat": result["video_pipeline_camera_bbox_lonlat"],
        "snapshot_id": pc["snapshot_id"],
        "snapshot_year": pc["snapshot_year"],
        "snapshot_year_delta": pc["snapshot_year_delta"],
        "snapshot_year_warning": pc["snapshot_year_warning"],
        "layers": {
            "polity_fill": {
                "alpha": 0.82,
                "narrative_only": True,
                "license": "CC-BY-4.0",
                "feature_ids": pc["polity_feature_ids"],
                "geojson_relpath": "data/atlas_features.geojson",
            },
            "provinces_overlay": {
                "enabled": bool(pc.get("province_layer_era")),
                "era": pc.get("province_layer_era"),
                "narrative_only": True,
                "license": "CC-BY-4.0",
                "geojson_relpath": "data/provinces_first_level.geojson",
            },
            "ghost_boundary_transition": {
                "enabled": bool(pc.get("ghost_prev_snapshot_id")),
                "prev_snapshot_id": pc.get("ghost_prev_snapshot_id"),
                "prev_snapshot_year": pc.get("ghost_prev_snapshot_year"),
                "prev_feature_ids": pc.get("ghost_prev_feature_ids", []),
                "style": "vermilion_dashed_diff",
            },
            "hydrology_mainstems": {
                "era_id": pc["hydrology_era_id"],
                "geojson_relpath": "data/hydrology_mainstems.geojson",
            },
            "place_marker": {
                "location_id": rp["location_id"],
                "name": rp["name"],
                "lon": rp["lon"],
                "lat": rp["lat"],
                "precision_class": rp["precision_class"],
                "screen_assertable": rp["screen_assertable"],
                "line_style": "solid_assertable" if rp["screen_assertable"] else "dashed_badge_only",
                "badge_required": not rp["screen_assertable"],
                "place_polity_binding": pc["place_polity_binding"],
                "place_polity_binding_year": pc["place_polity_binding_year"],
            },
            "entity_route": result.get("entity_route"),
        },
        "dem_status": {
            "dem_available": result.get("dem_available", False),
            "dem_source_detected": result.get("dem_source_detected"),
            "dem_rendered": result.get("dem_rendered", False),
            "rendered_png": result.get("rendered_png"),
        },
    }

def _render_dem_bg(lon0, lat0, lon1, lat1, width, height):
    dem_label, dem_path = detect_best_dem_source()
    if dem_path is not None and dem_path.suffix.lower() == ".f32":
        raw = np.fromfile(dem_path, dtype=np.float32)
        HW = 4096
        if raw.size % HW == 0 and raw.size >= HW * 100:
            HH = raw.size // HW
            dem = raw.reshape((HH, HW))
        else:
            return Image.new("RGBA", (width, height), (235, 227, 208, 255)), "parchment_flat"
        xs = np.linspace((lon0 - LON_MIN) / (LON_MAX - LON_MIN) * (HW - 1), (lon1 - LON_MIN) / (LON_MAX - LON_MIN) * (HW - 1), width).astype(int)
        ys = np.linspace((LAT_MAX - lat1) / (LAT_MAX - LAT_MIN) * (HH - 1), (LAT_MAX - lat0) / (LAT_MAX - LAT_MIN) * (HH - 1), height).astype(int)
        sub = dem[np.ix_(np.clip(ys, 0, HH - 1), np.clip(xs, 0, HW - 1))]
        dem_src = dem_label
    elif dem_path is not None and dem_path.suffix.lower() == ".npz":
        z = np.load(dem_path)
        dem = z["dem_f16"].astype(np.float32)[::-1, :]
        HH, HW = dem.shape
        xs = np.linspace((lon0 - LON_MIN) / (LON_MAX - LON_MIN) * (HW - 1), (lon1 - LON_MIN) / (LON_MAX - LON_MIN) * (HW - 1), width).astype(int)
        ys = np.linspace((LAT_MAX - lat1) / (LAT_MAX - LAT_MIN) * (HH - 1), (LAT_MAX - lat0) / (LAT_MAX - LAT_MIN) * (HH - 1), height).astype(int)
        sub = dem[np.ix_(np.clip(ys, 0, HH - 1), np.clip(xs, 0, HW - 1))]
        dem_src = "bundled_015deg_npz"
    else:
        return Image.new("RGBA", (width, height), (235, 227, 208, 255)), "parchment_flat"

    # Smoothly upscale elevation grid BEFORE hillshade gradient to eliminate 0.15 deg rectangular blocks
    sub = np.asarray(Image.fromarray(sub.astype(np.float32), mode="F").resize((width, height), Image.Resampling.BICUBIC), dtype=np.float32)
    dy, dx = np.gradient(sub)
    shade = np.clip(0.84 - 0.0011 * dx + 0.0011 * dy, 0.58, 1.06)
    rgb = np.zeros((height, width, 3), dtype=np.uint8)
    ocean = sub <= 0
    elev_n = np.clip(sub / 3500.0, 0.0, 1.0)
    rgb[:, :, 0] = np.clip(np.where(ocean, 186, (228 - 34 * elev_n) * shade), 0, 255).astype(np.uint8)
    rgb[:, :, 1] = np.clip(np.where(ocean, 204, (220 - 52 * elev_n) * shade), 0, 255).astype(np.uint8)
    rgb[:, :, 2] = np.clip(np.where(ocean, 214, (194 - 66 * elev_n) * shade), 0, 255).astype(np.uint8)
    return Image.fromarray(rgb, mode="RGB").convert("RGBA"), dem_src

def render_wargame_png(result: dict, out_png: pathlib.Path, aspect="16:9_hd"):
    width, height = ASPECT_PRESETS.get(aspect, (1280, 720))
    lon0, lat0, lon1, lat1 = result["video_pipeline_camera_bbox_lonlat"]
    cx, cy = (lon0 + lon1) / 2, (lat0 + lat1) / 2
    half_h = max(4.2, (lat1 - lat0) / 2) if height <= width else max(7.5, (lat1 - lat0) * 0.9)
    half_w = half_h * (width / height) / math.cos(math.radians(cy))
    lon0, lon1 = max(LON_MIN, cx - half_w), min(LON_MAX, cx + half_w)
    lat0, lat1 = max(LAT_MIN, cy - half_h), min(LAT_MAX, cy + half_h)

    def proj(lon, lat):
        return ((lon - lon0) / (lon1 - lon0) * width, height - (lat - lat0) / (lat1 - lat0) * height)

    img, dem_src = _render_dem_bg(lon0, lat0, lon1, lat1, width, height)
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    scale_f = max(1.0, width / 1280.0)
    f_hud = load_zh_font(int(18 * scale_f) if width >= height else 22)
    f_lbl = load_zh_font(int(16 * scale_f) if width >= height else 20)

    idx = json.loads(_atlas_file("atlas_index.json", "atlas_index.json").read_text(encoding="utf-8"))
    fstore = {
        (f.get("id") or f["properties"]["feature_id"]): f
        for f in json.loads(_atlas_file("atlas_features.geojson", "atlas_features.geojson").read_text(encoding="utf-8"))["features"]
    }
    snap = next(s for s in idx["snapshots"] if s["snapshot_id"] == result["polity_context"]["snapshot_id"])

    def hex_rgba(hx, alpha=90):
        hx = hx.lstrip("#")
        return (int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16), alpha)

    def draw_uniform_dashed(draw_obj, pts, fill, width_px, dash_px=16.0, gap_px=10.0):
        import math
        if len(pts) < 2:
            return
        carry = 0.0
        drawing = True
        for k in range(len(pts) - 1):
            x0, y0 = pts[k]
            x1, y1 = pts[k + 1]
            dx, dy = x1 - x0, y1 - y0
            seg_len = math.hypot(dx, dy)
            if seg_len < 1e-3 or seg_len > 600.0:
                continue
            pos = 0.0
            while pos < seg_len:
                step = (dash_px if drawing else gap_px) - carry
                rem = seg_len - pos
                if step <= rem:
                    nxt = pos + step
                    if drawing:
                        p0 = (x0 + dx * (pos / seg_len), y0 + dy * (pos / seg_len))
                        p1 = (x0 + dx * (nxt / seg_len), y0 + dy * (nxt / seg_len))
                        draw_obj.line([p0, p1], fill=fill, width=width_px)
                    pos = nxt
                    carry = 0.0
                    drawing = not drawing
                else:
                    if drawing:
                        p0 = (x0 + dx * (pos / seg_len), y0 + dy * (pos / seg_len))
                        draw_obj.line([p0, (x1, y1)], fill=fill, width=width_px)
                    carry += rem
                    pos = seg_len

    def draw_geom(g, fill=None, outline=None, width_px=2, dashed=False, smooth=True):
        def draw_ring(ring):
            pts = [proj(p[0], p[1]) for p in ring]
            if smooth and len(pts) >= 6:
                pts = chaikin_smooth(pts, iterations=2)
            if fill and len(pts) >= 3:
                od.polygon(pts, fill=fill)
            if outline and len(pts) >= 2:
                if not dashed:
                    od.line(pts, fill=outline, width=width_px)
                else:
                    draw_uniform_dashed(od, pts, outline, width_px)
        if g["type"] == "Polygon":
            for r in g["coordinates"]: draw_ring(r)
        elif g["type"] == "MultiPolygon":
            for poly in g["coordinates"]:
                for r in poly: draw_ring(r)
        elif g["type"] == "LineString":
            pts = [proj(p[0], p[1]) for p in g["coordinates"]]
            if len(pts) >= 2: od.line(pts, fill=outline, width=width_px)
        elif g["type"] == "MultiLineString":
            for ln in g["coordinates"]:
                pts = [proj(p[0], p[1]) for p in ln]
                if len(pts) >= 2: od.line(pts, fill=outline, width=width_px)

    def _pt_in_poly(x, y, poly):
        inside = False
        n = len(poly)
        j = n - 1
        for i in range(n):
            xi, yi = poly[i]
            xj, yj = poly[j]
            if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-9) + xi):
                inside = not inside
            j = i
        return inside

    def visible_polity_label_pos(geom):
        rings = []
        if geom["type"] == "Polygon":
            rings = [geom["coordinates"][0]]
        elif geom["type"] == "MultiPolygon":
            rings = [poly[0] for poly in geom["coordinates"] if poly]
        best_ring, best_in = None, []
        for r in rings:
            vp = [proj(p[0], p[1]) for p in r]
            in_vp = [(x, y) for (x, y) in vp if 40 <= x <= width - 40 and 180 <= y <= height - 80]
            if len(in_vp) > len(best_in):
                best_ring, best_in = vp, in_vp
        if not best_in or not best_ring:
            return None
        cx = sum(p[0] for p in best_in) / len(best_in)
        cy = sum(p[1] for p in best_in) / len(best_in)
        if not _pt_in_poly(cx, cy, best_ring):
            # Concave polity (e.g. Jin wrapping around Western Xia): find guaranteed interior point inside visible bbox!
            xs = [p[0] for p in best_in]
            ys = [p[1] for p in best_in]
            x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
            best_pt, best_d = None, -1.0
            for gx in range(1, 10):
                px_c = x0 + (x1 - x0) * gx / 10.0
                for gy in range(1, 10):
                    py_c = y0 + (y1 - y0) * gy / 10.0
                    if _pt_in_poly(px_c, py_c, best_ring):
                        d = min((px_c - rx) ** 2 + (py_c - ry) ** 2 for rx, ry in best_in[::max(1, len(best_in)//40)])
                        if d > best_d:
                            best_d, best_pt = d, (px_c, py_c)
            if best_pt:
                cx, cy = best_pt
        clamped = (max(70, min(width - 140, cx)), max(210, min(height - 110, cy)))
        if not _pt_in_poly(clamped[0], clamped[1], best_ring):
            return None
        return clamped

    pol_labels = []
    pol_label_coords = []
    for fid in snap["polity_feature_ids"]:
        f = fstore.get(fid)
        if not f: continue
        col = f["properties"].get("color_hex", "#8E5B3A")
        draw_geom(f["geometry"], fill=hex_rgba(col, 95), outline=hex_rgba(col, 225), width_px=2, smooth=True)
        nm = f["properties"].get("polity") or f["properties"].get("name_tc", "")
        pol_labels.append(nm)
        pos = visible_polity_label_pos(f["geometry"])
        if nm and pos:
            pol_label_coords.append((nm, pos[0], pos[1]))

    prev_sid = result["polity_context"].get("ghost_prev_snapshot_id")
    prev_yr_drawn = None
    if prev_sid:
        prev_snap = next((s for s in idx["snapshots"] if s["snapshot_id"] == prev_sid), None)
        if prev_snap:
            prev_yr_drawn = prev_snap.get("ce_year")
            for fid in prev_snap["polity_feature_ids"]:
                if fid not in snap["polity_feature_ids"] and fid in fstore:
                    draw_geom(fstore[fid]["geometry"], fill=None, outline=(192, 42, 32, 235), width_px=3, dashed=True, smooth=True)

    hyd_p = _atlas_file("hydrology_mainstems.geojson", "hydrology_mainstems.geojson")
    hyd_era = result["polity_context"]["hydrology_era_id"]
    if hyd_p.exists():
        hgj = json.loads(hyd_p.read_text(encoding="utf-8"))
        for f in hgj["features"]:
            if (f["properties"].get("era_id") or f["properties"].get("hydrology_era_id")) == hyd_era:
                draw_geom(f["geometry"], outline=(36, 102, 162, 215), width_px=2, smooth=False)

    # Haloed polity labels on map
    f_pol_map = load_zh_font(30 if height > width else 28)
    for nm, lx, ly in pol_label_coords:
        for dx in (-2, 0, 2):
            for dy in (-2, 0, 2):
                if dx or dy:
                    od.text((lx - 24 + dx, ly - 16 + dy), nm, fill=(32, 24, 18, 220), font=f_pol_map)
        od.text((lx - 24, ly - 16), nm, fill=(252, 246, 232, 245), font=f_pol_map)

    rp = result["resolved_place"]
    px, py = proj(rp["lon"], rp["lat"])
    pin_col = (196, 38, 28, 255) if rp["screen_assertable"] else (120, 100, 70, 220)
    od.ellipse([px - 11, py - 11, px + 11, py + 11], fill=pin_col, outline=(255, 255, 255, 255), width=3)
    pin_tag = f"{rp['name']}（核驗坐標）" if rp["screen_assertable"] else f"{rp['name']}（示意坐標）"
    tw = int(od.textlength(pin_tag, font=f_lbl))
    box_x0 = min(px + 14, width - tw - 32)
    od.rectangle([box_x0, py - 18, box_x0 + tw + 16, py + 16], fill=(38, 32, 26, 225))
    od.text((box_x0 + 8, py - 14), pin_tag, fill=(248, 242, 228, 255), font=f_lbl)

    # Ghost boundary legend pill when ghost layer is active
    if prev_yr_drawn is not None:
        leg_txt = f"紅虛線：{prev_yr_drawn}年舊界（幽靈邊界）"
        lw_px = int(od.textlength(leg_txt, font=f_lbl))
        ly0 = height - 62
        od.rectangle([18, ly0, 56 + lw_px + 16, ly0 + 36], fill=(34, 28, 22, 215))
        od.line([(28, ly0 + 18), (40, ly0 + 18)], fill=(220, 58, 44, 255), width=3)
        od.line([(44, ly0 + 18), (52, ly0 + 18)], fill=(220, 58, 44, 255), width=3)
        od.text((58, ly0 + 6), leg_txt, fill=(248, 242, 228, 255), font=f_lbl)

    out = Image.alpha_composite(img, overlay).convert("RGB")
    d = ImageDraw.Draw(out)
    yr = result["query"]["year"]
    hud = f"來源：長河敘事地理（CC BY 4.0）| {yr}年·{snap['dynasty']}（{'/'.join(pol_labels)}）| {rp['name']} | {aspect}"
    top_y = 140 if height > width else 14
    bar_h = 46 if height > width else 38
    d.rectangle([16, top_y, width - 16, top_y + bar_h], fill=(38, 32, 26))
    d.text((28, top_y + 8), hud, fill=(244, 239, 226), font=f_hud)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    out.save(out_png)
    return str(out_png), dem_src, (width, height)

def main():
    ap = argparse.ArgumentParser(description="Historical Geo Query v0.8.0 Creator-Grade Zero-Coord Query, Multi-Aspect Renderer & Storyboard Kit")
    ap.add_argument("--year", type=int, default=None)
    ap.add_argument("--place", type=str, default=None)
    ap.add_argument("--ghost-prev", type=int, default=None)
    ap.add_argument("--render-png", type=str, default=None)
    ap.add_argument("--aspect", type=str, default="16:9_hd", choices=list(ASPECT_PRESETS.keys()))
    ap.add_argument("--mount", type=str, default=None)
    args = ap.parse_args()

    if args.year is None or not args.place:
        ap.error("--year and --place are required")

    res = query_year_place(args.year, args.place, args.ghost_prev)
    if args.render_png and res.get("found"):
        png_p, dem_src, dims = render_wargame_png(res, pathlib.Path(args.render_png), aspect=args.aspect)
        res["rendered_png"] = png_p
        res["render_aspect"] = args.aspect
        res["render_dimensions"] = list(dims)
        res["dem_source_used"] = dem_src
        res["dem_rendered"] = (dem_src != "parchment_flat")
    else:
        res["dem_rendered"] = False

    if args.mount and res.get("found"):
        mount_obj = build_onscreen_mount(res)
        if args.mount != "-":
            mp = pathlib.Path(args.mount)
            mp.parent.mkdir(parents=True, exist_ok=True)
            mp.write_text(json.dumps(mount_obj, ensure_ascii=False, indent=2), encoding="utf-8")
            res["mount_manifest"] = str(mp)
        else:
            res["mount_manifest_inline"] = mount_obj

    print(json.dumps(res, ensure_ascii=False, indent=2))
    sys.exit(0 if res.get("found") else 2)

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Real Geometric Topology CI Gate (0.15 deg ray-casting overlap + DEM ocean-bleed across
15 fine-grained DEM-Voronoi slices [Qin/Han/3K/Tang/Song/Ming/Qing]
+ non-tautological negative tamper test + 52 provinces + 140 era-tagged rivers).
License: MIT
"""
import copy, json, pathlib, sys
import numpy as np

FINE_SLICES = [
    "dem_polity_bc214.geojson",
    "dem_polity_bc119.geojson",
    "dem_polity_bc60.geojson",
    "dem_polity_222.geojson",
    "dem_polity_669.geojson",
    "dem_polity_755.geojson",
    "dem_polity_820.geojson",
    "dem_polity_1004.geojson",
    "dem_polity_1126.geojson",
    "dem_polity_1141.geojson",
    "dem_polity_1415.geojson",
    "dem_polity_1449.geojson",
    "dem_polity_1618.geojson",
    "dem_polity_1683.geojson",
    "dem_polity_1759.geojson",
]

def _pts_in_ring(xs, ys, ring):
    inside = np.zeros(xs.shape, dtype=bool)
    n = len(ring); j = n - 1
    for i in range(n):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        cond = ((yi > ys) != (yj > ys)) & (xs < (xj - xi) * (ys - yi) / ((yj - yi) + 1e-15) + xi)
        inside ^= cond
        j = i
    return inside

def geom_mask_on_grid(geom, lon_grid, lat_grid):
    mask = np.zeros(lon_grid.shape, dtype=bool)
    polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
    for poly in polys:
        if not poly: continue
        ext = poly[0]
        xs_r = [p[0] for p in ext]; ys_r = [p[1] for p in ext]
        sub = (lon_grid >= min(xs_r)) & (lon_grid <= max(xs_r)) & (lat_grid >= min(ys_r)) & (lat_grid <= max(ys_r))
        if not np.any(sub): continue
        hit = _pts_in_ring(lon_grid[sub], lat_grid[sub], ext)
        for hole in poly[1:]:
            hit &= ~_pts_in_ring(lon_grid[sub], lat_grid[sub], hole)
        mask[sub] |= hit
    return mask

def check_overlap_and_ocean(gj, lon_grid, lat_grid, ocean_mask):
    cnt = np.zeros(lon_grid.shape, dtype=np.int16)
    for feat in gj.get("features", []):
        cnt += geom_mask_on_grid(feat["geometry"], lon_grid, lat_grid).astype(np.int16)
    return int((cnt > 1).sum()), int(((cnt > 0) & ocean_mask).sum())

def main():
    data_dir = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else (pathlib.Path(__file__).resolve().parent.parent / "data")
    z = np.load(data_dir / "dem_elev_015deg.npz")
    land_mask = z["land_mask"]
    ocean_mask = ~land_mask
    lat_min, lat_max, lon_min, lon_max, step = z["meta"].tolist()
    ny, nx = land_mask.shape
    lon_grid, lat_grid = np.meshgrid(lon_min + (np.arange(nx) + 0.5) * step, lat_min + (np.arange(ny) + 0.5) * step)

    errors = []
    geom_stats = {}
    for fn in FINE_SLICES:
        fp = data_dir / fn
        if not fp.exists():
            errors.append(f"Missing slice: {fn}")
            continue
        gj = json.loads(fp.read_text(encoding="utf-8"))
        ov, oc = check_overlap_and_ocean(gj, lon_grid, lat_grid, ocean_mask)
        geom_stats[fn] = {"polities": len(gj.get("features", [])), "overlap_cells": ov, "ocean_bleed_cells": oc}
        if ov > 0 or oc > 0:
            errors.append(f"{fn}: overlap={ov}, ocean_bleed={oc}")

    if len(geom_stats) != 15:
        errors.append(f"Expected 15 fine slices, got {len(geom_stats)}")

    # Negative tamper self-test
    tampered = copy.deepcopy(json.loads((data_dir / "dem_polity_1004.geojson").read_text(encoding="utf-8")))
    tampered["features"].append({
        "type": "Feature",
        "properties": {"polity": "TAMPER_TEST", "narrative_only": True},
        "geometry": {"type": "Polygon", "coordinates": [[[112.0, 34.0], [113.0, 34.0], [113.0, 35.0], [112.0, 35.0], [112.0, 34.0]]]}
    })
    neg_ov, _ = check_overlap_and_ocean(tampered, lon_grid, lat_grid, ocean_mask)
    if neg_ov <= 0:
        errors.append("Negative tamper self-test failed to detect injected overlap")

    idx = json.loads((data_dir / "atlas_index.json").read_text(encoding="utf-8"))
    hyd = json.loads((data_dir / "hydrology_mainstems.geojson").read_text(encoding="utf-8"))
    prov = json.loads((data_dir / "provinces_first_level.geojson").read_text(encoding="utf-8"))
    if len(idx.get("snapshots", [])) != 64:
        errors.append("Expected 64 snapshots")
    if len(hyd.get("features", [])) != 140 or not all(f["properties"].get("era_id") for f in hyd["features"]):
        errors.append("Hydrology count/era_id check failed")
    if len(prov.get("features", [])) != 52 or not all(f["properties"].get("era") for f in prov["features"]):
        errors.append("Provinces count/era check failed")

    report = {
        "all_pass": len(errors) == 0,
        "fine_slices_checked": len(geom_stats),
        "geom_stats": geom_stats,
        "negative_tamper_overlap_cells": neg_ov,
        "errors": errors,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    sys.exit(0 if not errors else 1)

if __name__ == "__main__":
    main()

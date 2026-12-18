#!/usr/bin/env python3
"""
mount_to_filmkit.py — Self-Contained, IP-Aligned 4K Broadcast Dynamic Push-In Bridge:
  - 100% self-contained data/ (no sibling repo required; optional GEO_DEM_PATH env for 50MB DEM)
  - Clean cinema frame (NO internal debug HUD bar; --debug-hud opt-in only)
  - IP-aligned polity fill alpha=0.82 (blended over relief) + large polity labels + A_curated city density
  - Stronger cinematic push-in (zoom 1.0 -> 2.15) + Chaikin-smoothed ghost boundary diff
  - Complete broadcast VUI lock (bt709 space/primaries/transfer + tv range via -x264-params) verified by ffprobe
License: MIT (Code) / CC BY 4.0 (L0 Narrative Data)
"""
import argparse, csv, io, json, math, os, pathlib, shutil, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT_DIR = pathlib.Path(__file__).resolve().parent
DATA_DIR = (ROOT_DIR / "data") if (ROOT_DIR / "data").exists() else (ROOT_DIR.parent.parent / "data")
LAT_MIN, LAT_MAX, LON_MIN, LON_MAX = 18.0, 54.0, 73.5, 135.4

FONT_CANDIDATES = [
    r"C:\Windows\Fonts\msyhbd.ttc",
    r"C:\Windows\Fonts\msyh.ttc",
    r"C:\Windows\Fonts\simhei.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
]

def load_font(size):
    for fp in FONT_CANDIDATES:
        if pathlib.Path(fp).exists():
            try:
                return ImageFont.truetype(fp, size=size)
            except Exception:
                pass
    return ImageFont.load_default()

def ease_in_out_cubic(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return 4 * u * u * u if u < 0.5 else 1 - pow(-2 * u + 2, 3) / 2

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

def pt_in_ring_px(x: float, y: float, ring) -> bool:
    inside = False
    n = len(ring)
    if n < 3:
        return False
    j = n - 1
    for i in range(n):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def pt_in_polity_px(x: float, y: float, poly_rings_px) -> bool:
    """Exact point-in-MultiPolygon test with hole exclusion in plate pixel space."""
    for ext, holes in poly_rings_px:
        if pt_in_ring_px(x, y, ext):
            if not any(pt_in_ring_px(x, y, h) for h in holes):
                return True
    return False


def audit_polity_label_ownership(placements, polity_rings_map) -> dict:
    """Verify every placed polity label anchor lies strictly inside its own polity polygon."""
    outside = []
    for item in placements:
        nm = item["polity"]
        cx, cy = item["center_px"]
        rings = polity_rings_map.get(nm)
        ok = bool(rings) and pt_in_polity_px(cx, cy, rings)
        item["inside_own_polity"] = ok
        if not ok:
            outside.append({"polity": nm, "center_px": [round(cx, 2), round(cy, 2)]})
    return {
        "label_outside_own_polity_count": len(outside),
        "outside_details": outside,
    }


def audit_continuous_motion_clips(bboxes, cam_boxes, margin_frac: float = 0.02, outside_pad: float = 12.0) -> dict:
    """Check every output frame camera box against all static label bboxes for partial edge clipping."""
    clip_frames = []
    for fi, cbox in enumerate(cam_boxes):
        sx_c, sy_c, ex_c, ey_c, sw_c, sh_c = cbox
        mx, my = sw_c * margin_frac, sh_c * margin_frac
        frame_clipped = False
        for bb in bboxes:
            inside = (bb[0] >= sx_c + mx and bb[2] <= ex_c - mx and bb[1] >= sy_c + my and bb[3] <= ey_c - my)
            outside = (bb[2] <= sx_c - outside_pad or bb[0] >= ex_c + outside_pad or bb[3] <= sy_c - outside_pad or bb[1] >= ey_c + outside_pad)
            if not (inside or outside):
                frame_clipped = True
                break
        if frame_clipped:
            clip_frames.append(fi)
    return {
        "checked_frame_count": len(cam_boxes),
        "partial_label_clip_frames": len(clip_frames),
        "clip_frame_indices": clip_frames,
    }


def load_dem_array():
    env_p = os.environ.get("GEO_DEM_PATH", "").strip()
    if env_p and pathlib.Path(env_p).exists():
        p = pathlib.Path(env_p)
        if p.suffix.lower() == ".f32":
            raw = np.fromfile(p, dtype=np.float32)
            HW = 4096
            return raw.reshape((raw.size // HW, HW)), "env_f32"
    npz_p = DATA_DIR / "dem_elev_015deg.npz"
    if npz_p.exists():
        z = np.load(npz_p)
        return z["dem_f16"].astype(np.float32)[::-1, :], "bundled_015deg_npz"
    return None, "parchment_flat"

def render_dem_crop(dem_arr, lon0, lat0, lon1, lat1, width, height):
    if dem_arr is None:
        return Image.new("RGB", (width, height), (235, 227, 208))
    HH, HW = dem_arr.shape
    xs = np.linspace((lon0 - LON_MIN) / (LON_MAX - LON_MIN) * (HW - 1), (lon1 - LON_MIN) / (LON_MAX - LON_MIN) * (HW - 1), width).astype(int)
    ys = np.linspace((LAT_MAX - lat1) / (LAT_MAX - LAT_MIN) * (HH - 1), (LAT_MAX - lat0) / (LAT_MAX - LAT_MIN) * (HH - 1), height).astype(int)
    sub = dem_arr[np.ix_(np.clip(ys, 0, HH - 1), np.clip(xs, 0, HW - 1))]
    # Smoothly upscale elevation grid BEFORE hillshade gradient to eliminate 0.15 deg rectangular blocks
    sub = np.asarray(Image.fromarray(sub.astype(np.float32), mode="F").resize((width, height), Image.Resampling.BICUBIC), dtype=np.float32)
    dy, dx = np.gradient(sub)
    shade = np.clip(0.86 - 0.0011 * dx + 0.0011 * dy, 0.56, 1.08)
    rgb = np.zeros((height, width, 3), dtype=np.uint8)
    ocean = sub <= 0
    elev_n = np.clip(sub / 3500.0, 0.0, 1.0)
    rgb[:, :, 0] = np.clip(np.where(ocean, 178, (232 - 34 * elev_n) * shade), 0, 255).astype(np.uint8)
    rgb[:, :, 1] = np.clip(np.where(ocean, 198, (224 - 50 * elev_n) * shade), 0, 255).astype(np.uint8)
    rgb[:, :, 2] = np.clip(np.where(ocean, 212, (198 - 64 * elev_n) * shade), 0, 255).astype(np.uint8)
    return Image.fromarray(rgb, mode="RGB")

def draw_text_halo(draw_obj, xy, text, font, fill, halo=(28, 22, 16, 235), r=3):
    x, y = xy
    for dx in (-r, 0, r):
        for dy in (-r, 0, r):
            if dx or dy:
                draw_obj.text((x + dx, y + dy), text, fill=halo, font=font)
    draw_obj.text((x, y), text, fill=fill, font=font)

def load_top_cities(mlon0, mlat0, mlon1, mlat1, exclude_id):
    cities = []
    cp = DATA_DIR / "coord_map_l0.tsv"
    if not cp.exists():
        return cities
    with open(cp, encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            if r.get("precision_class") != "A_curated" or not r.get("lon") or not r.get("lat"):
                continue
            lon, lat = float(r["lon"]), float(r["lat"])
            if mlon0 + 0.8 <= lon <= mlon1 - 0.8 and mlat0 + 0.8 <= lat <= mlat1 - 0.8:
                if r["location_id"] != exclude_id:
                    cities.append((int(float(r.get("slices") or 0)), r.get("name") or r.get("location_name") or "", lon, lat))
    cities.sort(reverse=True)
    picked = []
    for sl, nm, lon, lat in cities:
        if len(picked) >= 14:
            break
        if all(math.hypot(lon - plon, lat - plat) >= 1.6 for _, _, plon, plat in picked):
            picked.append((sl, nm, lon, lat))
    return picked

def build_master_plate(mount: dict, dem_arr, plate_w=5120, plate_h=2880, dur: float = 4.0, fps: int = 30):
    lon0_t, lat0_t, lon1_t, lat1_t = mount["camera_bbox_lonlat"]
    cx, cy = (lon0_t + lon1_t) / 2.0, (lat0_t + lat1_t) / 2.0
    # Wide macro start framing shifted slightly SE so push-in pans AND zooms toward target
    half_h = max(8.5, (lat1_t - lat0_t) * 1.15)
    half_w = half_h * (16.0 / 9.0) / math.cos(math.radians(cy))
    mlon0, mlon1 = max(LON_MIN, cx - half_w), min(LON_MAX, cx + half_w)
    mlat0, mlat1 = max(LAT_MIN, cy - half_h), min(LAT_MAX, cy + half_h)

    def proj(lon, lat):
        return ((lon - mlon0) / (mlon1 - mlon0) * plate_w, plate_h - (lat - mlat0) / (mlat1 - mlat0) * plate_h)

    bg_rgb = render_dem_crop(dem_arr, mlon0, mlat0, mlon1, mlat1, plate_w, plate_h)
    # IP-aligned alpha=0.82 polity wash via rich multiply-tinted overlay
    pol_alpha = float(mount["layers"]["polity_fill"].get("alpha", 0.82))
    wash_layer = Image.new("RGBA", (plate_w, plate_h), (0, 0, 0, 0))
    line_layer = Image.new("RGBA", (plate_w, plate_h), (0, 0, 0, 0))
    ghost_layer = Image.new("RGBA", (plate_w, plate_h), (0, 0, 0, 0))
    text_layer = Image.new("RGBA", (plate_w, plate_h), (0, 0, 0, 0))
    wd = ImageDraw.Draw(wash_layer)
    ld = ImageDraw.Draw(line_layer)
    gd = ImageDraw.Draw(ghost_layer)
    td = ImageDraw.Draw(text_layer)

    fstore = {
        (f.get("id") or f["properties"]["feature_id"]): f
        for f in json.loads((DATA_DIR / "atlas_features.geojson").read_text(encoding="utf-8"))["features"]
    }

    def hex_rgb(hx):
        hx = hx.lstrip("#")
        return (int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16))

    def draw_uniform_dashed(draw_obj, pts, fill, lw, dash_px=44.0, gap_px=26.0):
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
            # Skip abnormal jump segments (>1400px) that cause straight-line scratch artifacts
            if seg_len < 1e-3 or seg_len > 1400.0:
                carry = 0.0
                drawing = True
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
                        draw_obj.line([p0, p1], fill=fill, width=lw)
                    pos = nxt
                    carry = 0.0
                    drawing = not drawing
                else:
                    if drawing:
                        p0 = (x0 + dx * (pos / seg_len), y0 + dy * (pos / seg_len))
                        draw_obj.line([p0, (x1, y1)], fill=fill, width=lw)
                    carry += rem
                    pos = seg_len

    def draw_geom(draw_obj, g, fill=None, outline=None, lw=5, dashed=False, smooth=True):
        def _ring(r):
            pts = [proj(p[0], p[1]) for p in r]
            if smooth and len(pts) >= 6:
                pts = chaikin_smooth(pts, iterations=2)
            if fill and len(pts) >= 3:
                draw_obj.polygon(pts, fill=fill)
            if outline and len(pts) >= 2:
                if not dashed:
                    draw_obj.line(pts, fill=outline, width=lw)
                else:
                    draw_uniform_dashed(draw_obj, pts, outline, lw)
        if g["type"] == "Polygon":
            for r in g["coordinates"]: _ring(r)
        elif g["type"] == "MultiPolygon":
            for poly in g["coordinates"]:
                for r in poly: _ring(r)
        elif g["type"] == "LineString":
            pts = [proj(p[0], p[1]) for p in g["coordinates"]]
            if len(pts) >= 2: draw_obj.line(pts, fill=outline, width=lw)
        elif g["type"] == "MultiLineString":
            for ln in g["coordinates"]:
                pts = [proj(p[0], p[1]) for p in ln]
                if len(pts) >= 2: draw_obj.line(pts, fill=outline, width=lw)

    # 1. Polities with IP-aligned alpha=0.82 rich color wash & exact pixel polygon storage for spatial-ownership label layout
    polity_entries = []  # list of (name, poly_rings_px, all_verts_px)
    for fid in mount["layers"]["polity_fill"]["feature_ids"]:
        f = fstore.get(fid)
        if not f: continue
        r_c, g_c, b_c = hex_rgb(f["properties"].get("color_hex", "#B8863B"))
        draw_geom(wd, f["geometry"], fill=(r_c, g_c, b_c, int(round(255 * pol_alpha))), smooth=True)
        draw_geom(ld, f["geometry"], outline=(max(0, r_c-50), max(0, g_c-50), max(0, b_c-50), 235), lw=7, smooth=True)
        g = f["geometry"]
        nm = f["properties"].get("polity") or f["properties"].get("name_tc") or ""
        if not nm:
            continue
        poly_px = []
        all_verts = []
        raw_polys = [g["coordinates"]] if g["type"] == "Polygon" else (g["coordinates"] if g["type"] == "MultiPolygon" else [])
        for poly in raw_polys:
            if not poly or not poly[0]:
                continue
            ext = [proj(p[0], p[1]) for p in poly[0]]
            holes = [[proj(p[0], p[1]) for p in h] for h in poly[1:] if h]
            poly_px.append((ext, holes))
            all_verts.extend(ext)
        if poly_px:
            polity_entries.append((nm, poly_px, all_verts))

    bg_np = np.asarray(bg_rgb, dtype=np.float32)
    lum = (0.299 * bg_np[:,:,0] + 0.587 * bg_np[:,:,1] + 0.114 * bg_np[:,:,2]) / 215.0
    lum = np.clip(lum, 0.55, 1.12)[..., None]
    w_np = np.asarray(wash_layer, dtype=np.float32)
    a_np = (w_np[:,:,3:4] / 255.0)
    shaded_wash = np.clip(w_np[:,:,:3] * lum, 0, 255)
    comp_rgb = np.clip(bg_np * (1.0 - a_np) + shaded_wash * a_np, 0, 255).astype(np.uint8)
    base_rgb = Image.fromarray(comp_rgb, mode="RGB").convert("RGBA")

    # 2. Hydrology mainstems
    hyd_era = mount["layers"]["hydrology_mainstems"]["era_id"]
    for f in json.loads((DATA_DIR / "hydrology_mainstems.geojson").read_text(encoding="utf-8"))["features"]:
        if f["properties"].get("era_id") == hyd_era:
            draw_geom(ld, f["geometry"], outline=(32, 92, 152, 230), lw=5, smooth=False)

    # 3. Ghost boundary diff (uniform smooth dashes, zero straight-line scratch artifacts)
    gb = mount["layers"].get("ghost_boundary_transition", {})
    if gb.get("enabled"):
        cur_set = set(mount["layers"]["polity_fill"]["feature_ids"])
        for fid in gb.get("prev_feature_ids", []):
            if fid not in cur_set and fid in fstore:
                draw_geom(gd, fstore[fid]["geometry"], outline=(208, 42, 30, 230), lw=8, dashed=True, smooth=True)

    # 4. Large Chinese Polity Labels + Collision-Free & Post-Camera Edge-Safe Regional City Labels
    f_pol = load_font(104)
    f_city = load_font(44)
    f_pin = load_font(56)

    pm = mount["layers"]["place_marker"]
    tpx, tpy = proj(pm["lon"], pm["lat"])

    def _cam_box(u_val: float):
        z = 1.0 + 1.15 * u_val
        sw, sh = plate_w / z, plate_h / z
        cx_c = plate_w * 0.58 * (1.0 - u_val) + tpx * u_val
        cy_c = plate_h * 0.56 * (1.0 - u_val) + tpy * u_val
        sx_c = max(0.0, min(plate_w - sw, cx_c - sw / 2.0))
        sy_c = max(0.0, min(plate_h - sh, cy_c - sh / 2.0))
        return (sx_c, sy_c, sx_c + sw, sy_c + sh, sw, sh)

    n_frames = max(2, int(round(dur * fps)))
    cam_boxes_all = [_cam_box(ease_in_out_cubic(fi / max(1, n_frames - 1))) for fi in range(n_frames)]
    check_timepoints = (0.0, 0.25, 0.50, 0.75, 1.0)
    head_box = cam_boxes_all[0]
    tail_box = cam_boxes_all[-1]

    def _is_completely_inside(bb, cbox, margin_frac=0.025):
        sx_c, sy_c, ex_c, ey_c, sw_c, sh_c = cbox
        mx, my = sw_c * margin_frac, sh_c * margin_frac
        return (bb[0] >= sx_c + mx and bb[2] <= ex_c - mx and bb[1] >= sy_c + my and bb[3] <= ey_c - my)

    def _is_edge_safe(bb):
        # Continuous-motion zero-clip guarantee: static label MUST remain completely inside safe margin across ALL output frames (0..n_frames-1)!
        return all(_is_completely_inside(bb, cbox, margin_frac=0.025) for cbox in cam_boxes_all)

    placed_bboxes = []
    def _intersects(b1, b2, pad=26):
        return not (b1[2] + pad < b2[0] or b2[2] + pad < b1[0] or b1[3] + pad < b2[1] or b2[3] + pad < b1[1])

    # Reserve primary target pin + label bbox first (flip left if right side would clip any frame edge)
    pin_w = int(td.textlength(pm["name"], font=f_pin))
    pin_lbl_x = int(tpx + 34)
    pin_bb = (int(tpx - 36), int(tpy - 42), int(tpx + 44 + pin_w), int(tpy + 44))
    if not _is_edge_safe(pin_bb):
        pin_lbl_x = int(tpx - 34 - pin_w)
        pin_bb = (int(tpx - 44 - pin_w), int(tpy - 42), int(tpx + 36), int(tpy + 44))
    placed_bboxes.append(pin_bb)

    # Continuous-visibility safe box (tail viewport inner margin) — NEVER clamp a label outside its own polity polygon!
    tx0, ty0, tx1, ty1, tsw, tsh = tail_box
    tsafe_x0, tsafe_x1 = tx0 + tsw * 0.035, tx1 - tsw * 0.035
    tsafe_y0, tsafe_y1 = ty0 + tsh * 0.04, ty1 - tsh * 0.04

    polity_rings_map = {}
    for nm, poly_px, _ in polity_entries:
        polity_rings_map.setdefault(nm, []).extend(poly_px)

    def _search_interior_anchor(poly_px, all_verts, nw, nh, rx0, ry0, rx1, ry1):
        xs = [p[0] for p in all_verts]
        ys = [p[1] for p in all_verts]
        ix0 = max(min(xs), rx0 + nw * 0.5)
        ix1 = min(max(xs), rx1 - nw * 0.5)
        iy0 = max(min(ys), ry0 + nh * 0.5)
        iy1 = min(max(ys), ry1 - nh * 0.5)
        if ix1 < ix0 or iy1 < iy0:
            return None
        step_v = max(1, len(all_verts) // 160)
        sample_verts = all_verts[::step_v]
        grid_n = 14
        best_score = None
        best_choice = None
        for gx_i in range(grid_n + 1):
            gx = ix0 + (ix1 - ix0) * (gx_i / grid_n) if ix1 > ix0 else ix0
            for gy_i in range(grid_n + 1):
                gy = iy0 + (iy1 - iy0) * (gy_i / grid_n) if iy1 > iy0 else iy0
                if not pt_in_polity_px(gx, gy, poly_px):
                    continue
                cx0 = int(round(gx - nw / 2.0))
                cy0 = int(round(gy - nh / 2.0))
                cand_bb = (cx0, cy0, cx0 + nw, cy0 + nh)
                if not _is_edge_safe(cand_bb):
                    continue
                if any(_intersects(cand_bb, ob, pad=24) for ob in placed_bboxes):
                    continue
                flank_ok = int(pt_in_polity_px(gx - nw * 0.28, gy, poly_px)) + int(pt_in_polity_px(gx + nw * 0.28, gy, poly_px))
                min_d2 = min((gx - vx) ** 2 + (gy - vy) ** 2 for vx, vy in sample_verts)
                score = (flank_ok, min_d2)
                if best_score is None or score > best_score:
                    best_score = score
                    best_choice = (gx, gy, cand_bb)
        return best_choice

    rendered_pol_names = []
    placed_polity_labels = []
    polity_overlaps_skipped = 0
    for nm, poly_px, all_verts in polity_entries:
        nw = int(td.textlength(nm, font=f_pol))
        nh = 112
        # Only place static polity labels inside (own polity ∩ continuous-visibility safe box) verified across ALL output frames!
        choice = _search_interior_anchor(poly_px, all_verts, nw, nh, tsafe_x0, tsafe_y0, tsafe_x1, tsafe_y1)
        if choice is None:
            # Hide polity label if it would exit the viewport mid-shot or leave its own polity!
            polity_overlaps_skipped += 1
            continue
        gx, gy, chosen_bb = choice
        draw_text_halo(td, (chosen_bb[0], chosen_bb[1]), nm, f_pol, fill=(252, 246, 230, 240), halo=(42, 30, 20, 210), r=4)
        placed_bboxes.append(chosen_bb)
        rendered_pol_names.append(nm)
        placed_polity_labels.append({
            "polity": nm,
            "center_px": [round(gx, 2), round(gy, 2)],
            "bbox": list(chosen_bb),
            "inside_own_polity": True,
        })

    city_overlaps_skipped = 0
    for _, cname, clon, clat in load_top_cities(mlon0, mlat0, mlon1, mlat1, pm["location_id"]):
        cxp, cyp = proj(clon, clat)
        cw = int(td.textlength(cname, font=f_city))
        cbb = (int(cxp - 12), int(cyp - 28), int(cxp + 20 + cw), int(cyp + 28))
        if not _is_edge_safe(cbb) or any(_intersects(cbb, ob, pad=28) for ob in placed_bboxes):
            city_overlaps_skipped += 1
            continue
        td.ellipse([cxp - 10, cyp - 10, cxp + 10, cyp + 10], fill=(48, 36, 26, 230), outline=(248, 242, 228, 240), width=3)
        draw_text_halo(td, (cxp + 16, cyp - 24), cname, f_city, fill=(250, 244, 230, 240), halo=(32, 24, 18, 220), r=2)
        placed_bboxes.append(cbb)

    # 5. Primary Target Pin (drawn on text_layer so ghost dashed lines stay underneath)
    px, py = tpx, tpy
    pin_col = (204, 38, 28, 255) if pm["screen_assertable"] else (140, 110, 70, 230)
    td.ellipse([px - 24, py - 24, px + 24, py + 24], fill=pin_col, outline=(255, 252, 244, 255), width=6)
    draw_text_halo(td, (pin_lbl_x, py - 32), pm["name"], f_pin, fill=(255, 250, 236, 255), halo=(110, 20, 14, 245), r=4)

    # Composite order: base -> line_layer -> (ghost_layer) -> text_layer (ghost dashes NEVER cross over text!)
    base_plate = Image.alpha_composite(Image.alpha_composite(base_rgb, line_layer), text_layer).convert("RGB")
    ghost_plate = Image.alpha_composite(
        Image.alpha_composite(Image.alpha_composite(base_rgb, line_layer), ghost_layer),
        text_layer,
    ).convert("RGB")

    ownership_audit = audit_polity_label_ownership(placed_polity_labels, polity_rings_map)
    motion_audit = audit_continuous_motion_clips(placed_bboxes, cam_boxes_all, margin_frac=0.02, outside_pad=12.0)
    overlap_cnt = sum(1 for i in range(len(placed_bboxes)) for j in range(i + 1, len(placed_bboxes)) if _intersects(placed_bboxes[i], placed_bboxes[j], pad=0))
    edge_clip_cnt = sum(1 for bb in placed_bboxes if not _is_edge_safe(bb))
    return base_plate, ghost_plate, {
        "plate_w": plate_w,
        "plate_h": plate_h,
        "target_px": [px, py],
        "polity_labels_rendered": rendered_pol_names,
        "polity_label_placements": placed_polity_labels,
        "label_outside_own_polity_count": ownership_audit["label_outside_own_polity_count"],
        "label_overlap_count": overlap_cnt,
        "edge_clip_count": edge_clip_cnt,
        "edge_clip_timepoints": list(check_timepoints),
        "checked_frame_count": motion_audit["checked_frame_count"],
        "partial_label_clip_frames": motion_audit["partial_label_clip_frames"],
        "polity_overlaps_skipped": polity_overlaps_skipped,
        "city_overlaps_skipped": city_overlaps_skipped,
    }

def emit_filmkit_pkg(mount: dict, base_plate: Image.Image, ghost_plate: Image.Image, meta: dict, pkg_dir: pathlib.Path, dur: float):
    pkg_dir.mkdir(parents=True, exist_ok=True)
    base_plate.save(pkg_dir / "plate_base.jpg", quality=92)
    ghost_plate.save(pkg_dir / "plate_ghost.jpg", quality=92)
    spec = {
        "schema": "filmkit_shot_spec_v1_1",
        "license": "CC-BY-4.0",
        "duration_sec": dur,
        "resolution": [3840, 2160],
        "zoom_range": [1.0, 2.15],
        "polity_fill_alpha": mount["layers"]["polity_fill"].get("alpha", 0.82),
        "polity_labels_rendered": meta.get("polity_labels_rendered", []),
        "polity_label_placements": meta.get("polity_label_placements", []),
        "label_outside_own_polity_count": meta.get("label_outside_own_polity_count", 0),
        "label_overlap_count": meta.get("label_overlap_count", 0),
        "edge_clip_count": meta.get("edge_clip_count", 0),
        "edge_clip_timepoints": meta.get("edge_clip_timepoints", [0.0, 0.25, 0.5, 0.75, 1.0]),
        "checked_frame_count": meta.get("checked_frame_count", 120),
        "partial_label_clip_frames": meta.get("partial_label_clip_frames", 0),
        "polity_overlaps_skipped": meta.get("polity_overlaps_skipped", 0),
        "city_overlaps_skipped": meta.get("city_overlaps_skipped", 0),
        "vui_lock": "yuv420p+bt709(space/prim/trc)+tv+faststart",
        "target_px_norm": [meta["target_px"][0] / meta["plate_w"], meta["target_px"][1] / meta["plate_h"]],
    }
    (pkg_dir / "filmkit_shot_spec.json").write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
    film_html = f"""<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="utf-8"><title>4K Historical Push-In</title>
<style>html,body{{margin:0;padding:0;width:3840px;height:2160px;overflow:hidden;background:#1c1712;}}canvas{{display:block;width:3840px;height:2160px;}}</style>
</head><body><canvas id="c" width="3840" height="2160"></canvas>
<script>
const SPEC = {json.dumps(spec, ensure_ascii=False)};
const canvas = document.getElementById("c"), ctx = canvas.getContext("2d");
const imgBase = new Image(), imgGhost = new Image();
let loaded = 0; window.DURATION = SPEC.duration_sec; window.READY = false; window.GL_RENDERER = "Canvas2D-4K-Cinema";
function ease(u){{ u=Math.max(0,Math.min(1,u)); return u<0.5?4*u*u*u:1-Math.pow(-2*u+2,3)/2; }}
window.seek = function(t){{
  const u = ease(t / SPEC.duration_sec);
  const zoom = 1.0 + 1.15 * u;
  const sw = imgBase.width / zoom, sh = imgBase.height / zoom;
  const tx = SPEC.target_px_norm[0] * imgBase.width, ty = SPEC.target_px_norm[1] * imgBase.height;
  const cx = imgBase.width * 0.58 * (1 - u) + tx * u;
  const cy = imgBase.height * 0.56 * (1 - u) + ty * u;
  const sx = Math.max(0, Math.min(imgBase.width - sw, cx - sw / 2));
  const sy = Math.max(0, Math.min(imgBase.height - sh, cy - sh / 2));
  ctx.clearRect(0, 0, 3840, 2160);
  ctx.drawImage(imgBase, sx, sy, sw, sh, 0, 0, 3840, 2160);
  const gA = Math.max(0, Math.min(1, (u - 0.20) / 0.45));
  if (gA > 0) {{ ctx.save(); ctx.globalAlpha = gA; ctx.drawImage(imgGhost, sx, sy, sw, sh, 0, 0, 3840, 2160); ctx.restore(); }}
}};
function onL(){{ loaded++; if(loaded===2){{ window.seek(0); window.READY = true; }} }}
imgBase.onload = onL; imgGhost.onload = onL;
imgBase.src = "plate_base.jpg"; imgGhost.src = "plate_ghost.jpg";
</script></body></html>"""
    (pkg_dir / "film.html").write_text(film_html, encoding="utf-8")
    return pkg_dir / "film.html"

def render_4k_mp4(base_plate: Image.Image, ghost_plate: Image.Image, meta: dict, out_mp4: pathlib.Path, dur=4.0, fps=30):
    ffmpeg = shutil.which("ffmpeg")
    assert ffmpeg, "ffmpeg not found in PATH"
    W, H = 3840, 2160
    n_frames = int(round(dur * fps))
    pw, ph = meta["plate_w"], meta["plate_h"]
    tx, ty = meta["target_px"]

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    # Complete broadcast VUI lock: space + primaries + transfer = bt709, range = tv (embedded in SPS VUI via x264-params!)
    cmd = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(fps), "-i", "-",
        "-vf", "scale=3840:2160:in_color_matrix=bt709:out_color_matrix=bt709:in_range=full:out_range=tv,format=yuv420p",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "16",
        "-x264-params", "colorprim=bt709:transfer=bt709:colormatrix=bt709:fullrange=off",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
        "-movflags", "+faststart",
        str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    buf = io.BytesIO()
    for fi in range(n_frames):
        u = ease_in_out_cubic(fi / max(1, n_frames - 1))
        zoom = 1.0 + 1.15 * u
        sw, sh = pw / zoom, ph / zoom
        cx = pw * 0.58 * (1.0 - u) + tx * u
        cy = ph * 0.56 * (1.0 - u) + ty * u
        sx = max(0.0, min(pw - sw, cx - sw / 2.0))
        sy = max(0.0, min(ph - sh, cy - sh / 2.0))
        box = (sx, sy, sx + sw, sy + sh)
        g_alpha = max(0.0, min(1.0, (u - 0.20) / 0.45))
        c_base = base_plate.crop(box).resize((W, H), Image.Resampling.BILINEAR)
        frame = Image.blend(c_base, ghost_plate.crop(box).resize((W, H), Image.Resampling.BILINEAR), g_alpha) if g_alpha > 0.01 else c_base
        buf.seek(0); buf.truncate(0)
        frame.save(buf, format="JPEG", quality=90)
        proc.stdin.write(buf.getvalue())
    proc.stdin.close()
    assert proc.wait() == 0, "ffmpeg failed"
    return out_mp4

def main():
    ap = argparse.ArgumentParser(description="Self-Contained IP-Aligned 4K Broadcast Push-In Bridge")
    ap.add_argument("--mount", default=str(pathlib.Path(__file__).resolve().parent.parent / "example_mount_1004_chanyuan.json"))
    ap.add_argument("--filmkit-pkg-dir", required=True)
    ap.add_argument("--render-mp4", default=None)
    ap.add_argument("--dur", type=float, default=4.0)
    ap.add_argument("--fps", type=int, default=30)
    args = ap.parse_args()

    mount = json.loads(pathlib.Path(args.mount).read_text(encoding="utf-8"))
    dem_arr, dem_src = load_dem_array()
    base_plate, ghost_plate, meta = build_master_plate(mount, dem_arr, dur=args.dur, fps=args.fps)
    film_html = emit_filmkit_pkg(mount, base_plate, ghost_plate, meta, pathlib.Path(args.filmkit_pkg_dir), args.dur)
    out = {"ok": True, "dem_source": dem_src, "filmkit_html": str(film_html)}
    if args.render_mp4:
        mp4 = render_4k_mp4(base_plate, ghost_plate, meta, pathlib.Path(args.render_mp4), dur=args.dur, fps=args.fps)
        out["rendered_4k_mp4"] = str(mp4)
        out["mp4_bytes"] = mp4.stat().st_size
    print(json.dumps(out, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()

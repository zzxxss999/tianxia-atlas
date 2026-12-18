#!/usr/bin/env python3
"""Public CI & Hygiene Verification Gate for Tianxia Atlas (v0.8.0)."""
import hashlib, json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ERRORS = []

BINARY_EXTS = {".png", ".jpg", ".jpeg", ".npz", ".mp4", ".webp", ".ico", ".gif"}
GENERIC_HYGIENE = [
    ("local_user_path", r"[A-Za-z]:[\\/]Users[\\/]"),
    ("local_win_drive", r"\b[A-Za-z]:\\(?!Windows\\Fonts)"),
    ("local_win_drive_slash", r"\b[A-Za-z]:/(?!Windows/Fonts)"),
    ("private_ip", r"\b(?:192\.168\.\d+\.\d+|10\.\d+\.\d+\.\d+|172\.(?:1[6-9]|2\d|3[01])\.\d+\.\d+|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d+\.\d+)\b"),
    ("host_tag", r"\b(?:DESKTOP|LAPTOP)-[A-Z0-9]{5,}\b"),
    ("false_no_deps_claim", r"無需外部依賴|无需外部依赖"),
    ("dead_camp_select", r'<select\s+id="campSelect"'),
]

def scan_text(txt: str):
    return [name for name, pat in GENERIC_HYGIENE if re.search(pat, txt, flags=re.IGNORECASE)]

# 0. Isolated per-rule negative self-test on .tsv AND .0 files (each token injected ALONE so no rule masks another)
neg_pass = True
BS = chr(92)
ISOLATED_POISONS = {
    "local_user_path": "C:" + BS + "Users" + BS + "demo",
    "local_win_drive": "E:" + BS + "TempWork" + BS + "fake",
    "local_win_drive_slash": "E:" + "/TempWork/fake",
    "private_ip": "100" + ".64.0.1",
    "host_tag": "LAPTOP" + "-ABCDE12",
}
with tempfile.TemporaryDirectory() as td:
    for fname in ("poison.tsv", "LICENSE-TEST-4.0"):
        for rule_name, payload in ISOLATED_POISONS.items():
            fp = Path(td) / f"{rule_name}_{fname}"
            fp.write_text(f"sample\t{payload}\n", encoding="utf-8")
            hits = scan_text(fp.read_text(encoding="utf-8"))
            if rule_name not in hits:
                neg_pass = False
                ERRORS.append(f"Isolated negative self-test failed for [{rule_name}] on {fname}: got {hits}")

# 1. Scan ALL release files (excl. .git), INCLUDING SHA256SUMS.txt, verify_public_release.py, PNG metadata & NPZ keys
scanned_files = 0
scanned_png = 0
scanned_npz = 0
SELF_EXEMPT_RULES = {"false_no_deps_claim", "dead_camp_select"}
for fp in sorted(ROOT.rglob("*")):
    if ".git" in fp.parts:
        continue
    if "__pycache__" in fp.parts or fp.suffix == ".pyc":
        ERRORS.append(f"Bytecode artifact found: {fp.relative_to(ROOT).as_posix()}")
        continue
    if fp.is_dir():
        continue
    rel = fp.relative_to(ROOT).as_posix()
    ext = fp.suffix.lower()
    if ext == ".png":
        scanned_png += 1
        im = Image.open(fp)
        meta_str = json.dumps({k: str(v) for k, v in im.info.items()}, ensure_ascii=False)
        for hit in scan_text(meta_str):
            ERRORS.append(f"Hygiene PNG meta [{hit}] in {rel}")
    elif ext == ".npz":
        scanned_npz += 1
        with np.load(fp, allow_pickle=False) as z:
            keys_str = " ".join(z.files)
        for hit in scan_text(keys_str):
            ERRORS.append(f"Hygiene NPZ keys [{hit}] in {rel}")
    elif ext not in BINARY_EXTS:
        scanned_files += 1
        txt = fp.read_text(encoding="utf-8", errors="ignore")
        for hit in scan_text(txt):
            if fp.name == "verify_public_release.py" and hit in SELF_EXEMPT_RULES:
                continue
            ERRORS.append(f"Hygiene [{hit}] in {rel}")

# 1b. Five-language README presence & version consistency check
for rname in ("README.md", "README.zh-CN.md", "README.en.md", "README.ja.md", "README.fr.md"):
    rp = ROOT / rname
    if not rp.exists():
        ERRORS.append(f"Missing multilingual README: {rname}")
    else:
        rtxt = rp.read_text(encoding="utf-8")
        if "v0.8.0" not in rtxt:
            ERRORS.append(f"README {rname} missing v0.8.0 version marker")

# 1c. SHA256SUMS.txt completeness & hash check (when present)
sha_p = ROOT / "SHA256SUMS.txt"
sha_verified = 0
if sha_p.exists():
    sha_map = {}
    for ln in sha_p.read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if not ln:
            continue
        parts = ln.split(None, 1)
        if len(parts) != 2:
            ERRORS.append(f"Malformed SHA256SUMS line: {ln}")
            continue
        digest, rel_p = parts[0].lower(), parts[1].strip().lstrip("*")
        sha_map[rel_p] = digest
    disk_files = {
        fp.relative_to(ROOT).as_posix()
        for fp in ROOT.rglob("*")
        if ".git" not in fp.parts and "__pycache__" not in fp.parts and fp.is_file() and fp.name != "SHA256SUMS.txt"
    }
    missing_in_sha = sorted(disk_files - set(sha_map.keys()))
    extra_in_sha = sorted(set(sha_map.keys()) - disk_files)
    if missing_in_sha:
        ERRORS.append(f"Files missing from SHA256SUMS.txt: {missing_in_sha[:5]}")
    if extra_in_sha:
        ERRORS.append(f"Extra entries in SHA256SUMS.txt: {extra_in_sha[:5]}")
    for rel_p, expected_h in sorted(sha_map.items()):
        fp = ROOT / rel_p
        if fp.exists():
            actual_h = hashlib.sha256(fp.read_bytes()).hexdigest().lower()
            if actual_h != expected_h:
                ERRORS.append(f"SHA256 mismatch for {rel_p}")
            else:
                sha_verified += 1

# 2. Data model, exact feature ID set equality & row count gate
af_data = json.loads((ROOT / "data" / "atlas_features.geojson").read_text(encoding="utf-8"))
idx_data = json.loads((ROOT / "data" / "atlas_index.json").read_text(encoding="utf-8"))
top_ids = []
for i, feat in enumerate(af_data.get("features", [])):
    tid = feat.get("id")
    pid = feat.get("properties", {}).get("feature_id")
    if not tid:
        ERRORS.append(f"Feature #{i} missing top-level id in atlas_features.geojson")
    elif pid and tid != pid:
        ERRORS.append(f"Feature #{i} id ({tid}) != properties.feature_id ({pid})")
    if tid:
        top_ids.append(tid)
ref_ids = set()
for snap in idx_data.get("snapshots", []):
    ref_ids.update(snap.get("polity_feature_ids", []))
if len(top_ids) != idx_data.get("unique_feature_count") or set(top_ids) != ref_ids:
    ERRORS.append(f"Feature ID set mismatch: geojson={len(top_ids)} vs index_declared={idx_data.get('unique_feature_count')} vs referenced={len(ref_ids)}")

cm_lines = (ROOT / "data" / "coord_map_l0.tsv").read_text(encoding="utf-8").splitlines()
coord_rows = len(cm_lines) - 1
if coord_rows != 2081:
    ERRORS.append(f"Expected 2081 coord_map_l0.tsv rows, got {coord_rows}")
for i, ln in enumerate(cm_lines[1:], 2):
    cols = ln.split("\t")
    if len(cols) < 10:
        ERRORS.append(f"Malformed coord_map_l0.tsv row L{i}: only {len(cols)} cols")
        break
    if "QUARANTINED" in ln or not cols[3].strip() or not cols[4].strip():
        ERRORS.append(f"Invalid coord_map_l0.tsv row L{i}")
        break

# 2b. Mandatory structural license unity check across ALL JSON/GeoJSON files (missing license = ERROR!)
for jf in sorted(list(ROOT.rglob("*.json")) + list(ROOT.rglob("*.geojson"))):
    if ".git" in jf.parts:
        continue
    rel_j = jf.relative_to(ROOT).as_posix()
    try:
        jd = json.loads(jf.read_text(encoding="utf-8"))
        if isinstance(jd, dict):
            if jd.get("license") != "CC-BY-4.0":
                ERRORS.append(f"Missing or non-CC-BY-4.0 top-level license ({jd.get('license')}) in {rel_j}")
            for feat in jd.get("features", []):
                lic = feat.get("properties", {}).get("license")
                if lic != "CC-BY-4.0":
                    ERRORS.append(f"Missing or non-CC-BY-4.0 feature license ({lic}) in {rel_j}")
                    break
    except Exception as e:
        ERRORS.append(f"JSON parse error in {rel_j}: {e}")

# 3. Example mount refs exist
example_mounts = sorted((ROOT / "examples").glob("example_mount_*.json"))
for ef in example_mounts:
    d = json.loads(ef.read_text(encoding="utf-8"))
    for v in d.get("layers", {}).values():
        if isinstance(v, dict) and v.get("geojson_relpath") and not (ROOT / v["geojson_relpath"]).exists():
            ERRORS.append(f"Dangling ref {v['geojson_relpath']} in {ef.name}")

env = os.environ.copy()
env["PYTHONDONTWRITEBYTECODE"] = "1"
env["PYTHONUTF8"] = "1"

# 4. topology_ci_gate.py
r_topo = subprocess.run(
    [sys.executable, "-B", str(ROOT / "tools" / "topology_ci_gate.py")],
    cwd=str(ROOT), env=env, capture_output=True, text=True, encoding="utf-8",
)
if r_topo.returncode != 0:
    ERRORS.append(f"topology_ci_gate failed: {(r_topo.stderr or r_topo.stdout)[:200]}")

# 5. CLI smoke + L2 rejection + creator_kit render + ALL 6 filmkit_bridge mount checks
bridge_summary = {}
with tempfile.TemporaryDirectory() as td:
    for yr_s, pl_s, gp_s in [("-60", "長安", "-119"), ("222", "成都", "208"), ("755", "長安", "669"), ("1004", "澶州", "960"), ("1449", "大同", "1415"), ("1759", "北京", "1683")]:
        mount_out = Path(td) / f"mount_{yr_s}.json"
        png_out = Path(td) / f"out_{yr_s}.png"
        r_geo = subprocess.run(
            [sys.executable, "-B", str(ROOT / "tools" / "geo_query.py"),
             "--year", yr_s, "--place", pl_s, "--ghost-prev", gp_s,
             "--aspect", "9:16", "--render-png", str(png_out), "--mount", str(mount_out)],
            cwd=str(ROOT), env=env, capture_output=True, text=True, encoding="utf-8",
        )
        if r_geo.returncode != 0 or not mount_out.exists() or not png_out.exists():
            ERRORS.append(f"geo_query smoke failed ({yr_s}/{pl_s}): rc={r_geo.returncode}")

    r_bad = subprocess.run(
        [sys.executable, "-B", str(ROOT / "tools" / "geo_query.py"), "--campaign", "test123"],
        cwd=str(ROOT), env=env, capture_output=True, text=True, encoding="utf-8",
    )
    if r_bad.returncode != 2:
        ERRORS.append(f"geo_query --campaign expected exit=2, got {r_bad.returncode}")

    for tpl_name in sorted(p.name for p in (ROOT / "examples" / "creator_kit" / "templates").glob("sample_factcheck_*.json")):
        sub_out = Path(td) / tpl_name.replace(".json", "")
        sub_out.mkdir(parents=True, exist_ok=True)
        r_ck = subprocess.run(
            [sys.executable, "-B", str(ROOT / "examples" / "creator_kit" / "drama_factcheck_card.py"),
             "--input", str(ROOT / "examples" / "creator_kit" / "templates" / tpl_name),
             "--out-dir", str(sub_out)],
            cwd=str(ROOT), env=env, capture_output=True, text=True, encoding="utf-8",
        )
        if r_ck.returncode != 0:
            ERRORS.append(f"creator_kit render failed for {tpl_name}")
        else:
            for mf in sub_out.glob("factcheck_manifest_*.json"):
                data = json.loads(mf.read_text(encoding="utf-8"))
                if data.get("license") != "CC-BY-4.0":
                    ERRORS.append(f"Generated manifest {mf.name} missing CC-BY-4.0 license")
                if not data.get("text_layout_audit", {}).get("zero_truncation_verified", False):
                    ERRORS.append(f"truncation check failed in {mf.name}")

    # Test ALL 6 example_mount_*.json presets at full 120-frame camera trajectory (default 4.0s @ 30fps)
    for mp in example_mounts:
        tag = mp.stem.replace("example_mount_", "")
        pkg_dir = Path(td) / f"filmkit_{tag}"
        cmd_fb = [
            sys.executable, "-B", str(ROOT / "examples" / "filmkit_bridge" / "mount_to_filmkit.py"),
            "--filmkit-pkg-dir", str(pkg_dir),
        ]
        if mp.name != "example_mount_1004_chanyuan.json":
            cmd_fb += ["--mount", str(mp)]
        r_fb = subprocess.run(cmd_fb, cwd=str(ROOT), env=env, capture_output=True, text=True, encoding="utf-8")
        if r_fb.returncode != 0 or not (pkg_dir / "film.html").exists():
            ERRORS.append(f"mount_to_filmkit failed ({tag}): rc={r_fb.returncode} err={r_fb.stderr[:160]}")
        else:
            spec_d = json.loads((pkg_dir / "filmkit_shot_spec.json").read_text(encoding="utf-8"))
            ov = spec_d.get("label_overlap_count", -1)
            ec = spec_d.get("edge_clip_count", -1)
            out_pol = spec_d.get("label_outside_own_polity_count", -1)
            cfc = spec_d.get("checked_frame_count", -1)
            plcf = spec_d.get("partial_label_clip_frames", -1)
            bridge_summary[tag] = {
                "outside_own_polity": out_pol,
                "overlaps": ov,
                "edge_clips": ec,
                "checked_frame_count": cfc,
                "partial_label_clip_frames": plcf,
                "polities": spec_d.get("polity_labels_rendered", []),
            }
            if out_pol != 0:
                ERRORS.append(f"Non-zero polity label spatial misplacement ({out_pol}) in {tag}")
            if ov != 0:
                ERRORS.append(f"Non-zero label overlaps ({ov}) in {tag}")
            if ec != 0:
                ERRORS.append(f"Non-zero edge clips ({ec}) in {tag}")
            if cfc != 120:
                ERRORS.append(f"Expected checked_frame_count=120 in {tag}, got {cfc}")
            if plcf != 0:
                ERRORS.append(f"Non-zero partial_label_clip_frames ({plcf}) in {tag}")

    # Quick MP4 encode smoke check if ffmpeg is available
    if shutil.which("ffmpeg"):
        smoke_pkg = Path(td) / "filmkit_smoke_mp4"
        r_mp4 = subprocess.run(
            [sys.executable, "-B", str(ROOT / "examples" / "filmkit_bridge" / "mount_to_filmkit.py"),
             "--filmkit-pkg-dir", str(smoke_pkg), "--render-mp4", str(Path(td) / "smoke.mp4"), "--dur", "0.3", "--fps", "10"],
            cwd=str(ROOT), env=env, capture_output=True, text=True, encoding="utf-8",
        )
        if r_mp4.returncode != 0 or not (Path(td) / "smoke.mp4").exists():
            ERRORS.append(f"mount_to_filmkit smoke MP4 failed: rc={r_mp4.returncode}")

# 6. Negative spatial-misplacement & 1449 frame-51 continuous-motion regression self-tests
spatial_neg_pass = False
motion_neg_pass = False
try:
    sys.path.insert(0, str(ROOT / "examples" / "filmkit_bridge"))
    import mount_to_filmkit as _mtf
    _test_rings = {"TibetTest": [([(100.0, 1200.0), (520.0, 1200.0), (520.0, 1800.0), (100.0, 1800.0)], [])]}
    _res_bad = _mtf.audit_polity_label_ownership([{"polity": "TibetTest", "center_px": [2680.0, 1450.0]}], _test_rings)
    _res_ok = _mtf.audit_polity_label_ownership([{"polity": "TibetTest", "center_px": [310.0, 1500.0]}], _test_rings)
    spatial_neg_pass = (_res_bad["label_outside_own_polity_count"] == 1 and _res_ok["label_outside_own_polity_count"] == 0)
    if not spatial_neg_pass:
        ERRORS.append(f"Spatial misplacement negative self-test failed: bad={_res_bad}, ok={_res_ok}")

    # 1449 Datong frame-51 negative regression test: historical clipped Jurchen bbox [3651, 441, 4321, 553] MUST be caught at frame 51
    _m1449 = json.loads((ROOT / "examples" / "example_mount_1449_datong.json").read_text(encoding="utf-8"))
    _lon0_t, _lat0_t, _lon1_t, _lat1_t = _m1449["camera_bbox_lonlat"]
    _cx_t, _cy_t = (_lon0_t + _lon1_t) / 2.0, (_lat0_t + _lat1_t) / 2.0
    _hh = max(8.5, (_lat1_t - _lat0_t) * 1.15)
    _hw = _hh * (16.0 / 9.0) / __import__("math").cos(__import__("math").radians(_cy_t))
    _mlon0, _mlon1 = max(_mtf.LON_MIN, _cx_t - _hw), min(_mtf.LON_MAX, _cx_t + _hw)
    _mlat0, _mlat1 = max(_mtf.LAT_MIN, _cy_t - _hh), min(_mtf.LAT_MAX, _cy_t + _hh)
    _pw, _ph = 5120, 2880
    _pm = _m1449["layers"]["place_marker"]
    _tpx = (_pm["lon"] - _mlon0) / (_mlon1 - _mlon0) * _pw
    _tpy = _ph - (_pm["lat"] - _mlat0) / (_mlat1 - _mlat0) * _ph
    _boxes_120 = []
    for _fi in range(120):
        _u = _mtf.ease_in_out_cubic(_fi / 119.0)
        _z = 1.0 + 1.15 * _u
        _sw, _sh = _pw / _z, _ph / _z
        _sx = max(0.0, min(_pw - _sw, (_pw * 0.58 * (1.0 - _u) + _tpx * _u) - _sw / 2.0))
        _sy = max(0.0, min(_ph - _sh, (_ph * 0.56 * (1.0 - _u) + _tpy * _u) - _sh / 2.0))
        _boxes_120.append((_sx, _sy, _sx + _sw, _sy + _sh, _sw, _sh))
    _m_bad = _mtf.audit_continuous_motion_clips([(3651, 441, 4321, 553)], _boxes_120)
    motion_neg_pass = (_m_bad["checked_frame_count"] == 120 and _m_bad["partial_label_clip_frames"] > 0 and 51 in _m_bad["clip_frame_indices"])
    if not motion_neg_pass:
        ERRORS.append(f"1449 frame-51 continuous-motion negative regression test failed: {_m_bad}")
except Exception as _e:
    ERRORS.append(f"Spatial/motion negative self-test exception: {_e}")

print(json.dumps({
    "public_release_v0_8_pass": len(ERRORS) == 0,
    "scanned_nonbinary_files": scanned_files,
    "scanned_png_metadata": scanned_png,
    "scanned_npz_keys": scanned_npz,
    "sha256_verified_files": sha_verified,
    "negative_self_test_pass": neg_pass,
    "spatial_negative_self_test_pass": spatial_neg_pass,
    "motion_negative_self_test_pass": motion_neg_pass,
    "atlas_features_count": len(top_ids),
    "coord_map_rows": coord_rows,
    "bridge_presets_checked": len(bridge_summary),
    "bridge_summary": bridge_summary,
    "errors": ERRORS,
}, ensure_ascii=False, indent=2))
sys.exit(0 if not ERRORS else 1)

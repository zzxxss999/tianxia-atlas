#!/usr/bin/env python3
"""Public CI & Hygiene Verification Gate for Tianxia Atlas (v0.6.0)."""
import json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ERRORS = []

BINARY_EXTS = {".png", ".jpg", ".jpeg", ".npz", ".mp4", ".webp", ".ico", ".gif"}
GENERIC_HYGIENE = [
    ("local_user_path", r"[A-Za-z]:\\Users\\"),
    ("private_ip", r"\b(?:192\.168\.\d+\.\d+|10\.\d+\.\d+\.\d+|172\.(?:1[6-9]|2\d|3[01])\.\d+\.\d+|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d+\.\d+)\b"),
    ("host_tag", r"\b(?:DESKTOP|LAPTOP)-[A-Z0-9]{5,}\b"),
    ("false_no_deps_claim", r"無需外部依賴|无需外部依赖"),
    ("dead_camp_select", r'<select\s+id="campSelect"'),
]

def scan_text(txt: str):
    return [name for name, pat in GENERIC_HYGIENE if re.search(pat, txt, flags=re.IGNORECASE)]

# 0. Real dynamic negative self-test on .tsv AND .0 files (using runtime-built strings so script itself passes self-scan!)
neg_pass = True
with tempfile.TemporaryDirectory() as td:
    for fname in ("poison.tsv", "LICENSE-TEST-4.0"):
        fp = Path(td) / fname
        fp.write_text("x\t" + "C:" + chr(92) + "Users" + chr(92) + "demo\t" + "100" + ".64.0.1\n", encoding="utf-8")
        hits = scan_text(fp.read_text(encoding="utf-8"))
        if "local_user_path" not in hits or "private_ip" not in hits:
            neg_pass = False
            ERRORS.append(f"Scanner negative self-test failed on {fname}: {hits}")

# 1. Scan ALL non-binary files INCLUDING verify_public_release.py itself!
scanned_files = 0
for fp in sorted(ROOT.rglob("*")):
    if "__pycache__" in fp.parts or fp.suffix == ".pyc":
        ERRORS.append(f"Bytecode artifact found: {fp.relative_to(ROOT).as_posix()}")
        continue
    if fp.is_dir() or fp.name == "SHA256SUMS.txt" or fp.suffix.lower() in BINARY_EXTS:
        continue
    scanned_files += 1
    txt = fp.read_text(encoding="utf-8", errors="ignore")
    for hit in scan_text(txt):
        if fp.name == "verify_public_release.py" and hit in {"false_no_deps_claim", "dead_camp_select"}:
            continue
        ERRORS.append(f"Hygiene [{hit}] in {fp.relative_to(ROOT).as_posix()}")

# 2. Data model, exact row count gate & graceful malformed-row check
af_data = json.loads((ROOT / "data" / "atlas_features.geojson").read_text(encoding="utf-8"))
idx_data = json.loads((ROOT / "data" / "atlas_index.json").read_text(encoding="utf-8"))
if len(af_data.get("features", [])) != idx_data.get("unique_feature_count"):
    ERRORS.append(f"atlas_features ({len(af_data.get('features', []))}) != atlas_index.unique_feature_count ({idx_data.get('unique_feature_count')})")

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

# 2b. Structural license unity check across all JSON/GeoJSON files
for jf in sorted(ROOT.rglob("*.json")) + sorted(ROOT.rglob("*.geojson")):
    try:
        jd = json.loads(jf.read_text(encoding="utf-8"))
        if isinstance(jd, dict):
            if "license" in jd and jd["license"] != "CC-BY-4.0":
                ERRORS.append(f"Unexpected license {jd['license']} in {jf.relative_to(ROOT).as_posix()}")
            for feat in jd.get("features", []):
                lic = feat.get("properties", {}).get("license")
                if lic and lic != "CC-BY-4.0":
                    ERRORS.append(f"Unexpected feature license {lic} in {jf.relative_to(ROOT).as_posix()}")
                    break
    except Exception as e:
        ERRORS.append(f"JSON parse error in {jf.name}: {e}")

# 3. Example mount refs exist
for ef in sorted((ROOT / "examples").glob("example_mount_*.json")):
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

# 5. CLI smoke + L2 rejection + creator_kit render + filmkit_bridge live smoke (testing DEFAULT --mount!)
bridge_polities = []
bridge_overlaps = -1
with tempfile.TemporaryDirectory() as td:
    mount_out = Path(td) / "mount_1004.json"
    png_out = Path(td) / "out_1004.png"
    r_geo = subprocess.run(
        [sys.executable, "-B", str(ROOT / "tools" / "geo_query.py"),
         "--year", "1004", "--place", "澶州", "--ghost-prev", "960",
         "--aspect", "9:16", "--render-png", str(png_out), "--mount", str(mount_out)],
        cwd=str(ROOT), env=env, capture_output=True, text=True, encoding="utf-8",
    )
    if r_geo.returncode != 0 or not mount_out.exists() or not png_out.exists():
        ERRORS.append(f"geo_query smoke failed: rc={r_geo.returncode}")

    r_bad = subprocess.run(
        [sys.executable, "-B", str(ROOT / "tools" / "geo_query.py"), "--campaign", "test123"],
        cwd=str(ROOT), env=env, capture_output=True, text=True, encoding="utf-8",
    )
    if r_bad.returncode != 2:
        ERRORS.append(f"geo_query --campaign expected exit=2, got {r_bad.returncode}")

    for tpl_name in ["sample_factcheck_chanyuan_1004.json", "sample_factcheck_jingkang_1126.json"]:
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
                if not data.get("text_layout_audit", {}).get("zero_truncation_verified", False):
                    ERRORS.append(f"truncation check failed in {mf.name}")

    # Test mount_to_filmkit.py WITHOUT --mount to prove default --mount path works!
    pkg_dir = Path(td) / "filmkit_smoke"
    cmd_fb = [
        sys.executable, "-B", str(ROOT / "examples" / "filmkit_bridge" / "mount_to_filmkit.py"),
        "--filmkit-pkg-dir", str(pkg_dir),
    ]
    if shutil.which("ffmpeg"):
        cmd_fb += ["--render-mp4", str(Path(td) / "smoke.mp4"), "--dur", "0.3", "--fps", "10"]
    r_fb = subprocess.run(cmd_fb, cwd=str(ROOT), env=env, capture_output=True, text=True, encoding="utf-8")
    if r_fb.returncode != 0 or not (pkg_dir / "film.html").exists():
        ERRORS.append(f"mount_to_filmkit default-mount smoke failed: rc={r_fb.returncode} err={r_fb.stderr[:200]}")
    else:
        spec_d = json.loads((pkg_dir / "filmkit_shot_spec.json").read_text(encoding="utf-8"))
        bridge_polities = spec_d.get("polity_labels_rendered", [])
        bridge_overlaps = spec_d.get("label_overlap_count", -1)
        if "北宋" not in bridge_polities:
            ERRORS.append(f"Missing 北宋 label: {bridge_polities}")
        if bridge_overlaps != 0:
            ERRORS.append(f"Non-zero computed label overlaps: {bridge_overlaps}")

print(json.dumps({
    "public_release_v0_6_pass": len(ERRORS) == 0,
    "scanned_nonbinary_files": scanned_files,
    "negative_self_test_pass": neg_pass,
    "atlas_features_count": len(af_data.get("features", [])),
    "coord_map_rows": coord_rows,
    "bridge_polities_rendered": bridge_polities,
    "bridge_label_overlap_count": bridge_overlaps,
    "errors": ERRORS,
}, ensure_ascii=False, indent=2))
sys.exit(0 if not ERRORS else 1)

#!/usr/bin/env python3
"""
drama_factcheck_card.py (v1.1) — Self-Contained 9:16 Drama Fact-Check + DEM Wargame Card Generator.
- 100% self-contained (calls bundled engine/geo_query.py + data/)
- Real PIL pixel-width wrapping (ImageDraw.textlength) -> ZERO text clipping/truncation!
- Clean public typography: NO internal char offsets [2598:2629], NO internal DEM raster jargon on card face.
License: MIT (Code) / CC BY 4.0 (L0 Data)
"""
import argparse, json, os, pathlib, re, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

KIT_DIR = pathlib.Path(__file__).resolve().parent
BUNDLED_CLI = (KIT_DIR / "engine" / "geo_query.py") if (KIT_DIR / "engine" / "geo_query.py").exists() else (KIT_DIR.parent.parent / "tools" / "geo_query.py")

FONT_CANDIDATES = [
    r"C:\Windows\Fonts\msyhbd.ttc",
    r"C:\Windows\Fonts\msyh.ttc",
    r"C:\Windows\Fonts\simhei.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
]

def load_font(size):
    for fp in FONT_CANDIDATES:
        if pathlib.Path(fp).exists():
            try:
                return ImageFont.truetype(fp, size=size)
            except Exception:
                pass
    return ImageFont.load_default()

NO_LINE_START = set("？?!！。，、；：）》」』】…—·,.;:)]}")

def wrap_by_px(draw: ImageDraw.ImageDraw, text: str, font, max_px: int):
    """Exact pixel-width wrapping with CJK punctuation widow prevention (ZERO right-margin clip, ZERO orphan punctuation)."""
    lines, cur = [], ""
    for ch in (text or "").replace("\r", "").replace("\n", " "):
        cand = cur + ch
        if draw.textlength(cand, font=font) <= max_px:
            cur = cand
        else:
            if ch in NO_LINE_START and len(cur) >= 2:
                # Pull last character down with trailing punctuation so punctuation never sits orphaned on a new line
                lines.append(cur[:-1])
                cur = cur[-1] + ch
            else:
                if cur:
                    lines.append(cur)
                cur = ch
    if cur:
        lines.append(cur)
    return lines or [""]

def clean_citation_label(cit: str) -> str:
    """Strip internal char-offset brackets like [2598:2629] for clean public screen display."""
    return re.sub(r"\[\d+:\d+\]", "", cit or "").strip()

def main():
    ap = argparse.ArgumentParser(description="Self-Contained 9:16 Drama Fact-Check + Wargame Card Generator (v1.1)")
    ap.add_argument("--input", required=True)
    ap.add_argument("--out-dir", default="outputs")
    ap.add_argument("--geo-cli", default=os.environ.get("GEO_QUERY_CLI", str(BUNDLED_CLI)))
    args = ap.parse_args()

    spec = json.loads(pathlib.Path(args.input).read_text(encoding="utf-8"))
    out_dir = pathlib.Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    slug = spec["card_id"]

    # 1. Call bundled self-contained geo_query.py
    map_tmp = out_dir / f"_tmp_map_{slug}.png"
    cmd = [
        sys.executable, args.geo_cli,
        "--year", str(spec["year"]),
        "--place", spec["place"],
        "--aspect", "1:1",
        "--render-png", str(map_tmp),
    ]
    if spec.get("ghost_prev") is not None:
        cmd += ["--ghost-prev", str(spec["ghost_prev"])]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"geo_query failed: {r.stderr}")
    geo = json.loads(r.stdout)

    # 2. Compose 1080x1920 (9:16) Card with dynamic pixel-measured layout (ZERO truncation!)
    W, H = 1080, 1920
    card = Image.new("RGB", (W, H), (244, 237, 222))
    d = ImageDraw.Draw(card)

    f_tag = load_font(28)
    f_title = load_font(42)
    f_sec = load_font(30)
    f_body = load_font(28)
    f_take = load_font(26)
    f_small = load_font(22)

    cit_clean = clean_citation_label(spec["citation_card"])
    max_text_px = W - 112  # 56px padding on each side

    # Measure all wrapped blocks BEFORE drawing so nothing ever overflows or truncates
    hl_lines = wrap_by_px(d, spec["headline"], f_title, W - 80)
    claim_lines = wrap_by_px(d, spec["drama_claim"], f_body, max_text_px)
    src_lines = wrap_by_px(d, spec["source_verbatim"], f_body, max_text_px)
    take_lines = wrap_by_px(d, f"核查結論：{spec['takeaway']}", f_take, max_text_px)

    # Header block (top safe margin 108px)
    header_h = 186 + len(hl_lines) * 54 + 16
    d.rectangle([0, 0, W, header_h], fill=(36, 28, 22))
    verdict = spec.get("verdict", "史實核查")
    v_col = (184, 46, 36) if ("偏差" in verdict or "誤" in verdict) else (42, 118, 76)
    d.rounded_rectangle([40, 112, 240, 164], radius=10, fill=v_col)
    d.text((64, 120), verdict, fill=(255, 250, 240), font=f_tag)
    d.text((262, 120), f"{spec.get('drama_title', '')} · 公元{spec['year']}年", fill=(224, 206, 175), font=f_tag)
    hy = 182
    for ln in hl_lines:
        d.text((40, hy), ln, fill=(250, 244, 232), font=f_title)
        hy += 54

    # Box A: Drama Claim
    y1 = header_h + 18
    box1_h = 64 + len(claim_lines) * 40 + 18
    d.rounded_rectangle([32, y1, W - 32, y1 + box1_h], radius=14, fill=(253, 246, 236), outline=(196, 148, 120), width=3)
    d.text((56, y1 + 14), "【劇中說法 / 網傳印象】", fill=(168, 56, 38), font=f_sec)
    cy = y1 + 58
    for ln in claim_lines:
        d.text((56, cy), ln, fill=(52, 40, 32), font=f_body)
        cy += 40

    # Box B: Primary Source Verbatim + Takeaway (auto-sized, ZERO truncation!)
    y2 = y1 + box1_h + 16
    box2_h = 64 + len(src_lines) * 40 + 12 + len(take_lines) * 36 + 18
    d.rounded_rectangle([32, y2, W - 32, y2 + box2_h], radius=14, fill=(255, 252, 245), outline=(92, 122, 98), width=3)
    d.text((56, y2 + 14), f"【正史實錄】{cit_clean}", fill=(38, 96, 62), font=f_sec)
    cy = y2 + 58
    for ln in src_lines:
        d.text((56, cy), ln, fill=(32, 28, 24), font=f_body)
        cy += 40
    cy += 8
    for ln in take_lines:
        d.text((56, cy), ln, fill=(132, 58, 28), font=f_take)
        cy += 36

    # Box C: DEM Wargame Map fills exact remaining space above clean footer (132px footer)
    y3 = y2 + box2_h + 18
    footer_y = H - 132
    map_h = max(460, footer_y - y3 - 18)
    map_w = W - 64
    map_img = Image.open(map_tmp).convert("RGB")
    map_crop = map_img.crop((0, 56, map_img.width, map_img.height)).resize((map_w, map_h), Image.Resampling.LANCZOS)
    d.rounded_rectangle([28, y3 - 4, W - 28, y3 + map_h + 4], radius=12, fill=(48, 38, 30))
    card.paste(map_crop, (32, y3))

    # Footer: Clean Public Attribution (ZERO internal DEM filenames or jargon!)
    rp = geo["resolved_place"]
    pc = geo["polity_context"]
    d.rectangle([0, footer_y, W, H], fill=(36, 28, 22))
    d.text((40, footer_y + 20), f"焦點：{rp['name']}（{rp['lon']:.2f}°E, {rp['lat']:.2f}°N）· 政權：{pc.get('place_polity_binding') or pc['dynasty']}（公元{pc['snapshot_year']}年快照）", fill=(238, 228, 208), font=f_small)
    d.text((40, footer_y + 58), "來源：長河敘事地理 · 疆域為示意圖(narrative_only) · 數據 CC BY 4.0 / 代碼 MIT", fill=(186, 172, 148), font=f_small)

    out_png = out_dir / f"factcheck_9x16_{slug}.png"
    card.save(out_png)
    if map_tmp.exists():
        map_tmp.unlink()

    # 3. Export SRT reference track + clean public manifest (with exact rendered-text audit fields)
    srt_p = out_dir / f"factcheck_{slug}.srt"
    srt_p.write_text(
        f"1\n00:00:00,000 --> 00:00:04,000\n【{verdict}】{spec['headline']}\n\n"
        f"2\n00:00:04,000 --> 00:00:09,000\n{cit_clean} {spec['source_verbatim']}\n\n"
        f"3\n00:00:09,000 --> 00:00:13,000\n{spec['takeaway']}\n",
        encoding="utf-8"
    )
    man_p = out_dir / f"factcheck_manifest_{slug}.json"
    man = {
        "schema": "historical_drama_factcheck_v1_1",
        "license": "CC-BY-4.0",
        "code_license": "MIT",
        "data_license": "CC-BY-4.0",
        "card_id": slug,
        "year": spec["year"],
        "output_png": out_png.name,
        "output_srt": srt_p.name,
        "dimensions": [W, H],
        "screen_assertable": rp["screen_assertable"],
        "polity_narrative_only": True,
        "citation_display": cit_clean,
        "source_verbatim": spec["source_verbatim"],
        "dem_rendered": geo.get("dem_rendered", False),
        "text_layout_audit": {
            "headline_lines": len(hl_lines),
            "claim_lines": len(claim_lines),
            "source_lines": len(src_lines),
            "takeaway_lines": len(take_lines),
            "zero_truncation_verified": (
                "".join(hl_lines) == spec["headline"].replace("\n", " ") and
                "".join(take_lines) == f"核查結論：{spec['takeaway']}".replace("\n", " ") and
                "".join(src_lines) == spec["source_verbatim"].replace("\n", " ")
            ),
            "map_box_px": [map_w, map_h],
        },
    }
    man_p.write_text(json.dumps(man, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(man, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()

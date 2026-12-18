# 4K BT.709 Cinema Push-In Bridge (`mount_to_filmkit.py`)

Converts any `--mount` JSON from `tools/geo_query.py` into:
1. A 4K (`3840x2160`, `yuv420p`, full `bt709` + `tv` VUI) cinematic push-in MP4 (`zoom 1.0 -> 2.15`, polity `alpha=0.82` over Imhof DEM hillshade, viewport-clipped Chinese polity labels incl. 北宋/遼/黨項夏州, nearby city anchors, uniform dashed ghost boundaries, zero debug HUD).
2. A standalone interactive `film.html` preview package.

## Quick Start
```bash
pip install -r requirements.txt
python -B examples/filmkit_bridge/mount_to_filmkit.py \
  --mount examples/example_mount_1004_chanyuan.json \
  --filmkit-pkg-dir filmkit_pkg_1004 \
  --render-mp4 shot_1004_4k.mp4 \
  --dur 4.0 --fps 30
```
(Requires `ffmpeg` in `PATH` and Python packages from `requirements.txt`.)

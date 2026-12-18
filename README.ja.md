# 天下疆域 Tianxia Atlas

[繁體中文](README.md) · [简体中文](README.zh-CN.md) · [English](README.en.md) · **日本語** · [Français](README.fr.md)

天下疆域は**歴史的領域の叙事データと描画ツール**（紀元前403年–1911年）です。現代の領土・測量・法定境界データではありません。すべての政権ポリゴンは `narrative_only=true` と明記された歴史叙事用の図示です。

`(年, 地名)` を入力すると、歴史上の政権帰属の解決、歴史座標の検証、前王朝の「幽霊境界」との対照、そして 9:16 縦型史実検証カードや 4K BT.709 カメラムーブ映像のワンコマンド出力ができます。歴史系クリエイター、ドキュメンタリー編集者、オープンソース研究者向け。データは出典明記で商用利用可能です。

> **状態**：`experimental` 実験的オープンリリース（L0 公開層、`v0.8.0`）。インターフェースとデータ構造は変更される可能性があります。更新は不定期で、データ誤りの報告は Issue で歓迎しますが、応答期限は保証しません。

## コアモジュール（`v0.8.0`）

1. **ゼロ座標・歴史地理クエリ CLI（`tools/geo_query.py`）**：`--year`、`--place`、`--ghost-prev`、`--aspect`、`--render-png`、`--mount` に対応。**歴史スナップショット64点**（紀元前403年–1911年）、**政権フィーチャ98件**、**0.15° DEM-Voronoi 細粒度スライス15枚**（秦 `-214`、前漢 `-119/-60`、三国 `222`、唐 `669/755/820`、宋 `1004/1126/1141`、明 `1415/1449/1618`、清 `1683/1759`）、**検証済み座標2,081件**、主要河川28本 × 5期 = 140の時代別水系ジオメトリ、一級行政区52、0.15° DEM 地形ベースを同梱。
2. **オフライン対話型アトラス（`viewer/index.html`）**：外部 CDN 依存ゼロ、URL ディープリンク（`#year=&ghost=&hydro=&prov=`）と動的 `hashchange` に対応、15スライスのクイックジャンプ付きでブラウザで直接開けます。
3. **9:16 史実検証カードキット（`examples/creator_kit/`）**：ピクセル単位の自動折り返し（句読点ぶら下げ防止付き）、平滑化 DEM ベース、0–13秒編集参考 SRT トラック付き。
4. **4K BT.709 カメラムーブブリッジ（`examples/filmkit_bridge/mount_to_filmkit.py`）**：`--mount` JSON（既定 `examples/example_mount_1004_chanyuan.json`）を読み、3840×2160 `yuv420p`、全4項目 `bt709`/`tv` VUI のプッシュイン MP4 と対話型 `film.html` を出力。

## クイックスタート

```bash
pip install -r requirements.txt
python -B tools/geo_query.py --year 1004 --place 澶州 --ghost-prev 960 --aspect 9:16 --render-png out_1004.png --mount mount_1004.json
python -B tools/verify_public_release.py
```

## 再現可能な例

安史の乱前夜（755）、澶淵の盟（1004）、靖康の変（1126）、土木の変（1449）、撫順の戦い（1618）の 9:16 検証カード5枚：

```bash
python -B examples/creator_kit/drama_factcheck_card.py --input examples/creator_kit/templates/sample_factcheck_anshi_755.json --out-dir examples/creator_kit/outputs
python -B examples/creator_kit/drama_factcheck_card.py --input examples/creator_kit/templates/sample_factcheck_chanyuan_1004.json --out-dir examples/creator_kit/outputs
python -B examples/creator_kit/drama_factcheck_card.py --input examples/creator_kit/templates/sample_factcheck_jingkang_1126.json --out-dir examples/creator_kit/outputs
python -B examples/creator_kit/drama_factcheck_card.py --input examples/creator_kit/templates/sample_factcheck_tumu_1449.json --out-dir examples/creator_kit/outputs
python -B examples/creator_kit/drama_factcheck_card.py --input examples/creator_kit/templates/sample_factcheck_fushun_1618.json --out-dir examples/creator_kit/outputs
```

成果物：`examples/creator_kit/outputs/factcheck_9x16_*.png`。汎用 mount 例6点：`examples/example_mount_755_changan.json`、`example_mount_1004_chanyuan.json`、`example_mount_1126_kaifeng.json`、`example_mount_1141_hangzhou.json`、`example_mount_1449_datong.json`、`example_mount_1618_liaoyang.json`。

## データと品質ゲート

- **座標精度（`precision_class`）**：`A_curated` は検証済みで断言可能な歴史座標。`B_narrative_*` と全政権ポリゴンは `narrative_only=true` の叙事図示層。
- **`tools/topology_ci_gate.py`**：全15枚の細粒度 0.15° DEM-Voronoi スライスに対するピクセル単位のゼロ重なり・ゼロ海域溢出検証（36ピクセル負向改竄セルフテスト含む）。その他のスナップショットはマクロ図示ポリゴン。
- **`tools/verify_public_release.py`**：全非バイナリファイル（`SHA256SUMS.txt`、拡張子なし・`.0` ライセンスファイル含む）と PNG/NPZ メタデータを走査し、ルール別独立負向注入テスト、全 JSON/GeoJSON の必須 `CC-BY-4.0` ライセンス検証、98フィーチャ ID 整合性、全5枚の検証カードおよび全6種の4Kブリッジ描画のラベル重複・端切れゼロを検証。
- データ出典と構成は `DATA_PROVENANCE.md` を参照。

## ライセンスと出典明記

- **コード**：MIT（`LICENSE-CODE-MIT`）
- **データ**：CC BY 4.0（`LICENSE-DATA-CC-BY-4.0`）— 出典明記で商用・再配布可：**出典：天下疆域（CC BY 4.0）**

質問とデータ訂正：https://github.com/zzxxss999/tianxia-atlas/issues

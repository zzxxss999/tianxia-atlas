# Tianxia Atlas 天下疆域

[繁體中文](README.md) · [简体中文](README.zh-CN.md) · [English](README.en.md) · [日本語](README.ja.md) · **Français**

Tianxia Atlas est un **jeu de données de géographie narrative historique et une boîte à outils de rendu** (403 av. J.-C. – 1911). Ce ne sont ni des données de territoire moderne, ni de levé topographique, ni de frontières légales. Tous les polygones de régimes sont marqués `narrative_only=true` : ce sont des illustrations historiques.

À partir d'un couple `(année, lieu)`, il résout l'appartenance historique à un régime, vérifie les coordonnées historiques, superpose la « frontière fantôme » de la dynastie précédente et génère en une commande des cartes de vérification 9:16 ou des plans 4K BT.709 avec mouvement de caméra. Conçu pour les créateurs d'histoire, les monteurs documentaires et les chercheurs open source. Les données sont utilisables commercialement avec attribution.

> **Statut** : version ouverte `experimental` (couche publique L0, `v0.8.0`). Les interfaces et structures de données peuvent évoluer ; les mises à jour sont irrégulières. Les signalements d'erreurs via Issues sont bienvenus, sans garantie de délai de réponse.

## Modules principaux (`v0.8.0`)

1. **CLI de géographie historique sans coordonnées (`tools/geo_query.py`)** : prend en charge `--year`, `--place`, `--ghost-prev`, `--aspect`, `--render-png`, `--mount` ; fournit **64 instantanés historiques** (403 av. J.-C. – 1911), **98 entités de régimes**, **15 tranches fines DEM-Voronoi 0,15°** (Qin `-214`, Han occidentaux `-119/-60`, Trois Royaumes `222`, Tang `669/755/820`, Song `1004/1126/1141`, Ming `1415/1449/1618`, Qing `1683/1759`), **2 081 coordonnées vérifiées**, 28 fleuves principaux × 5 époques = 140 géométries fluviales par époque, 52 contours administratifs de premier niveau et un fond de terrain DEM 0,15°.
2. **Atlas interactif hors ligne (`viewer/index.html`)** : zéro dépendance CDN externe, liens profonds par URL (`#year=&ghost=&hydro=&prov=`) avec écoute `hashchange` et 15 raccourcis d'époque ; s'ouvre directement dans le navigateur.
3. **Kit de cartes de vérification 9:16 (`examples/creator_kit/`)** : retour à la ligne au pixel près (anti-ponctuation orpheline), fond DEM lissé, pistes SRT de référence de montage 0–13 s incluses.
4. **Pont mouvement de caméra 4K BT.709 (`examples/filmkit_bridge/mount_to_filmkit.py`)** : lit un JSON `--mount` (par défaut `examples/example_mount_1004_chanyuan.json`) et produit un MP4 3840×2160 `yuv420p` avec métadonnées VUI `bt709`/`tv` complètes, plus un `film.html` interactif.

## Démarrage rapide

```bash
pip install -r requirements.txt
python -B tools/geo_query.py --year 1004 --place 澶州 --ghost-prev 960 --aspect 9:16 --render-png out_1004.png --mount mount_1004.json
python -B tools/verify_public_release.py
```

## Exemples reproductibles

Cinq cartes de vérification 9:16 — Veille d'An Lushan (755), traité de Chanyuan (1004), incident de Jingkang (1126), crise de Tumu (1449) et bataille de Fushun (1618) :

```bash
python -B examples/creator_kit/drama_factcheck_card.py --input examples/creator_kit/templates/sample_factcheck_anshi_755.json --out-dir examples/creator_kit/outputs
python -B examples/creator_kit/drama_factcheck_card.py --input examples/creator_kit/templates/sample_factcheck_chanyuan_1004.json --out-dir examples/creator_kit/outputs
python -B examples/creator_kit/drama_factcheck_card.py --input examples/creator_kit/templates/sample_factcheck_jingkang_1126.json --out-dir examples/creator_kit/outputs
python -B examples/creator_kit/drama_factcheck_card.py --input examples/creator_kit/templates/sample_factcheck_tumu_1449.json --out-dir examples/creator_kit/outputs
python -B examples/creator_kit/drama_factcheck_card.py --input examples/creator_kit/templates/sample_factcheck_fushun_1618.json --out-dir examples/creator_kit/outputs
```

Résultats : `examples/creator_kit/outputs/factcheck_9x16_*.png` ; six exemples mount génériques : `examples/example_mount_755_changan.json`, `example_mount_1004_chanyuan.json`, `example_mount_1126_kaifeng.json`, `example_mount_1141_hangzhou.json`, `example_mount_1449_datong.json`, `example_mount_1618_liaoyang.json`.

## Données et contrôles qualité

- **Précision des coordonnées (`precision_class`)** : `A_curated` = coordonnées historiques vérifiées et affirmables ; `B_narrative_*` et tous les polygones de régimes relèvent de la couche d'illustration `narrative_only=true`.
- **`tools/topology_ci_gate.py`** : contrôles au pixel près — zéro chevauchement, zéro débordement en mer — sur les 15 tranches fines DEM-Voronoi 0,15° (auto-test de falsification négative de 36 pixels inclus) ; les autres instantanés sont des polygones d'illustration macro.
- **`tools/verify_public_release.py`** : analyse tous les fichiers non binaires (y compris `SHA256SUMS.txt`, sans extension et licences `.0`) ainsi que les métadonnées PNG/NPZ, exécute des tests négatifs isolés par règle, impose le champ `CC-BY-4.0` sur chaque JSON/GeoJSON, vérifie les 98 identifiants d'entités et teste les 5 cartes et les 6 préréglages 4K sans chevauchement ni découpe de texte.
- Sources et composition des données : voir `DATA_PROVENANCE.md`.

## Licence et attribution

- **Code** : MIT (`LICENSE-CODE-MIT`)
- **Données** : CC BY 4.0 (`LICENSE-DATA-CC-BY-4.0`) — usage commercial et redistribution autorisés avec attribution : **Source : Tianxia Atlas (CC BY 4.0)**

Questions et corrections de données : https://github.com/zzxxss999/tianxia-atlas/issues

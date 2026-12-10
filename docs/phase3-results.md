# Phase 3(GeoPandas)の結果と Phase 1 との突き合わせ

Phase 1(QGIS GUI)の正解(docs/phase1-results.md)と比べた結果。**すべての段階で地物数が完全に一致し、面積合計の相対誤差は最大 3.83e-16(突合の目安 0.1% = 1e-3 を大きく下回る)。** 重ね合わせ(overlay)の前の段階は相対誤差 0 だった。

- ノートブック: notebooks/phase3_geopandas.ipynb(上から順に実行すると data/raw/ から最終結果まで進む)
- 出力: data/processed/geopandas/(Phase 1 の正解のファイルは上書きしていない)
- 実行環境: .venv の Python 3.14.7、geopandas 1.2.0、shapely 2.2.0(GEOS 3.14.1)、pyproj 3.8.0(PROJ 9.8.1)、pyogrio 0.13.0(GDAL 3.12.4)、pandas 3.1.0
  - QGIS 3.44.15 は GEOS・PROJ が同じ版で、GDAL だけ 3.13.3
- 確認日: 2026-12-09

## 1. 段階ごとの結果(qgis-to-geopandas の compare())

比較相手は data/processed/<名前>.gpkg。面積は両側とも GeoPandas の `.area`(EPSG:6675 の平面上)で測った。CRS は `to_crs` でそろえず、一致することを assert で確かめた(すべて EPSG:6675)。

| Phase 1 の手順 | GeoPandas の変数 | 比較相手(data/processed/) | 地物数 | 面積合計の相対誤差 | 結果 |
|---|---|---|---|---|---|
| ③-2 | `muni` | n03_municipalities_6675.gpkg | 69 | 0 | OK |
| ③-4 D | `substations` | substations_6675.gpkg | 228 | —(点。id の集合が一致) | OK |
| ④-2 | `muni_count` | n03_substation_count_6675.gpkg | 69 | 0 | OK |
| ⑤-2 C | `buf5` | substation_buffer10km_6675.gpkg | 228 | 0 | OK |
| ⑤-2 E | `buf_dissolved` | substation_buffer10km_dissolved_6675.gpkg | 1 | 0 | OK |
| ⑥-3 | `coverage`(最終結果) | n03_coverage_clean_6675.gpkg | 69 | 3.83e-16 | OK |

段階ごとに確かめた値(ノートブックの各セル):
- 市区町村: N03 1,033 → 所属未定地の除外 1,031 → 融合 69
- 変電所の点: 面 230・点 18 → 代表点 230 → 結合 248 → 除外 228。代表点は Phase 1 の polygon_points_6675 と id で 230 件対応し、距離の最大 0.0
- 件数集計: NUMPOINTS の合計 228、0 件の市区町村 12 件、豊橋市(23201)17。Phase 1 と N03_007 で 69 件対応し、値の違う市区町村 0
- バッファ 1 つの面積: 309,016,994.37494737 m²(`quad_segs=5`。初期値 16 では 313,654,849.05459404 m² で、相対誤差 0.01500)
- 最終結果: covered_m2 の合計 4,984,168,833.306412 m²(Phase 1 の列の値 4,984,168,833.306398 との相対誤差 2.6787696958552708e-15)/ cover_ratio の最小 0.8047917679929357・最大 1.000000000000007 / 県全体のカバー率 0.9642250700829227
- 保存したファイルを読み直して 69 件・EPSG:6675・10 列 + geometry、列名は Phase 1 と一致

## 2. 最終結果の突き合わせ(N03_007 ごと)

data/processed/n03_coverage_clean_6675.gpkg(Phase 1)と notebooks の `coverage`(= data/processed/geopandas/n03_coverage_clean_6675.gpkg)を、N03_007 をキーにして `merge(how="outer", indicator=True)` で比べた。

| 項目 | 結果 | 突合の目安 |
|---|---|---|
| 地物数 | 69(両方にある 69・片方にしかない 0) | 完全一致 → OK |
| cover_ratio の差の最大 | 1.4432899320127035e-14(新城市 23221。どちらも 0.832253 と表示される) | 十分小さい → OK |
| cover_ratio の差が 0 でない市区町村 | 66 件(Phase 2 は 0 件) | — |
| muni_area_m2 の差の最大 | 3.933906555175781e-06 m²(0 でない 68 件) | — |
| covered_m2 の差の最大 | 4.5299530029296875e-06 m²(0 でない 67 件) | — |
| 不正な図形 | 両方とも 0 件 | — |

## 3. 差の原因の確認

cover_ratio の差(66 件)の原因を、qgis-to-geopandas の「不一致のときの確認順」に沿って確かめた。

1. CRS・バッファの分割数・sjoin の predicate・NULL の扱い: overlay の前の段階がすべて相対誤差 0 で一致しているため、原因から外せる
2. 不正な図形: 両方とも 0 件
3. muni_area_m2 と covered_m2 の両方に、同じくらいの差(4e-6 m² 前後)がある。muni_area_m2 は overlay の前の図形から測るため、overlay だけでは説明できない
4. Phase 1 の n03_substation_count_6675 と `muni_count` の図形を、**両方とも GeoPandas で測り直す**と、市区町村ごとの差の最大 0.0・0 でない件数 0

**結論**: 図形は Phase 1 と同じ。muni_area_m2・covered_m2 の差は、列の値を計算した道具の違い(Phase 1 は QGIS のフィールド計算機の `area($geometry)`、Phase 3 は GeoPandas の `.area`)による丸め誤差。cover_ratio は分子と分母の両方を別の道具で計算したため、66 件で最後の桁が違う。Phase 2 で 0 件だったのは、分子も分母も QGIS で計算したため。

## 4. わかったこと

- **段階ごとに比べると、ずれが入り込んだ場所を絞り込める**: 最終結果だけでなく途中の段階も同じ関数で比べ、rel が 0 から 0 でない値に変わる段階を探す
- **件数の一致は「同じもの」の一致ではない**: 中身が入れ替わっても件数は変わらない(打ち消し合い)。点は id の集合、市区町村は N03_007 で 1 対 1 に対応させる
- **何と何を比べたかで誤差の大きさが変わる**: 同じ covered_m2 の合計でも、「QGIS が計算して保存した列」と比べると 2.68e-15、「Phase 1 の図形を GeoPandas で測り直した値」と比べると 3.83e-16。測る道具が両側で同じなら、図形の違いだけが残る
- **差の大きさの見積もり**: 差 ≈ 相対誤差 × 値の大きさ。丸め誤差(1e-15 程度)× 市区町村の面積(1e9 m² 程度)≈ 1e-6 m² で、実際の 4e-6 m² と同じ桁
- **予想が外れたら、見立てを直して確かめ直す**: 「ずれは overlay から」という予想は、muni_area_m2 にも差があったことで外れた。「図形は同じで計算の道具が違う」と見立てを直し、両側を同じ道具で測り直す確認で検証した
- **cover_ratio は 1 をわずかに超えることがある**: 最大 1.000000000000007。0〜1 の判定には許容幅を入れる

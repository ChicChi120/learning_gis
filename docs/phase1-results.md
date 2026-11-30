# Phase 1(QGIS GUI)の結果 = Phase 2・3 の正解

Phase 2(PyQGIS)と Phase 3(GeoPandas)の結果は、この表の値と突き合わせる。

- 突合の目安: 地物数は完全一致、面積合計は相対誤差 0.1% 未満
- CRS: すべて EPSG:6675(JGD2011 / 平面直角座標系 第 VII 系)、単位 m
- 面積: `area($geometry)`(EPSG:6675 の平面上の面積)。`$area`(楕円体面上の面積)ではない
- QGIS: 3.44.15 LTR
- 入力: data/raw/N03-20260101_23_GML/N03-20260101_23.shp(N03、2026-01-01 基準)、data/raw/osm_substation_aichi_20261029.geojson(OSM、2026-10-29 取得)

## 1. 出力ファイルごとの値

| 手順 | ファイル(data/processed/) | GPKG 内のレイヤ名 | 型 | 地物数 | 面積合計など |
|---|---|---|---|---|---|
| ③-1 | substation_points_6675.gpkg | substation_points_6675 | Point | 18 | — |
| ③-2 | n03_municipalities_6675.gpkg | n03_municipalities_6675 | MultiPolygon | 69 | 5.16909e+09 m²(≒ 5,169.09 km²) |
| ③-4 A | polygon_6675.gpkg | **p** | Polygon | 230 | 1,928,451.731 m²(11/30 に Phase 2 のスクリプトで Phase 1 のファイルを測って追記) |
| ③-4 B | polygon_points_6675.gpkg | polygon_points_6675 | Point | 230 | — |
| ③-4 C | merged_6675.gpkg | merged_6675 | Point | 248 | — |
| ③-4 D | substations_6675.gpkg | substations_6675 | Point | 228 | — |
| ④-2 | n03_substation_count_6675.gpkg | n03_substation_count_6675 | MultiPolygon | 69 | NUMPOINTS の合計 228 |
| ⑤-2 C | substation_buffer10km_6675.gpkg | substation_buffer10km_6675 | MultiPolygon | 228 | 70,455,874,717.488 m²(1 つ 309,016,994 m²。11/30 訂正: 以前は丸めた 1 つの面積 × 228 = 70,455,874,632 m² と記録) |
| ⑤-2 E | substation_buffer10km_dissolved_6675.gpkg | substation_buffer10km_dissolved_6675 | MultiPolygon | 1 | 7,291,783,627 m² |
| ⑤-3 F | n03_coverage_6675.gpkg | n03_coverage_6675 | MultiPolygon | 69 | muni_area_m2 の合計 5.16909e+09 m² / covered_m2 の合計 4.98417e+09 m² |
| ⑥-3 | **n03_coverage_clean_6675.gpkg**(最終結果) | n03_coverage_clean_6675 | MultiPolygon | 69 | n03_coverage_6675 と同じ値。列は N03_001〜N03_005・N03_007・NUMPOINTS・muni_area_m2・covered_m2・cover_ratio の 10 列 |

## 2. 処理ごとの確認値

### ③ 前処理
- 所属未定地(N03_007 = '23000')を除外: 面積 約 3.08 km²(全体の約 0.059%)、変電所 0 件
- ③-4 D の除外 20 件 = id 指定 2 件 + substation = 'traction' 17 件 + disused = 'yes' 1 件(重なりなし)
  - 除外の式: `"id" NOT IN ('node/1551659855', 'way/566534529') AND coalesce("substation", '') <> 'traction' AND coalesce("disused", '') <> 'yes'`
- 内部保証点は「パーツごとに作成」のチェックを外して作る(ALL_PARTS = False)

### ④ 件数集計
- NUMPOINTS の合計: 228(= substations_6675 の地物数。どこにも入らない点 0、二重に数えた点 0)
- NUMPOINTS = 0 の市区町村: 12 件
- 豊橋市の NUMPOINTS: 17

### ⑤ バッファ・カバー率
- バッファの設定: 距離 10,000 m、セグメント数 5、融合なし(融合は別の手順で実行)
- バッファ 1 つの面積: 309,016,994 m²(正二十角形の理論値 20 × ½ × 10,000² × sin 18° と一致。円 314.16 km² より約 1.6% 小さい)
- 融合で消えた重なり: 70,455,874,717.488 − 7,291,783,627.094 = 63,164,091,090.394 m²(11/30 訂正: ファイルの実際の面積合計で計算し直した)
- 交差の結果: 69 件(どの市区町村もバッファと重なる)
- cover_ratio: 最小 0.804792(南知多町)、最大 1
- NUMPOINTS = 0 の 12 件の cover_ratio: 0.804792〜1
- 県全体のカバー率: 4.98417e+09 ÷ 5.16909e+09 ≈ 0.964
- 豊田市(N03_007 = 23211): muni_area_m2 918,142,941.46 m²、covered_m2 838,676,895.60 m²、cover_ratio 0.9134(11/30 訂正: 以前は豊橋市と誤記)
- 豊橋市(N03_007 = 23201): muni_area_m2 261,997,361.39 m²、covered_m2 261,997,361.39 m²、cover_ratio 0.9999999999999994(交差の丸め誤差のため、ちょうど 1 にはならない)

## 3. Phase 2・3 で揃える設定
- バッファの分割数: QGIS のセグメント数 5 は「4 分の 1 円あたりの辺の数」。GeoPandas / Shapely の初期値は QGIS と同じとは限らないため、公式ドキュメントで確かめて揃える。揃えないと面積が 0.1% 以上ずれうる
- 面積の計算: EPSG:6675 の平面上で計算する
- 所属未定地の除外、変電所の除外条件、内部保証点(Point on surface)の使用は 3 フェーズで同じにする

## 4. 結果の限界
- 他県の変電所を含めていないため、県境に接する市区町村(北設楽郡など)のカバー率は実際より低めに出ている可能性がある
- n03_coverage_6675 には、融合したバッファ側の OSM の列(変電所 1 か所分の属性、48 列)も入っている。誤解の原因になるため、⑥-3 でこの列を除いた n03_coverage_clean_6675 を最終結果とする。Phase 2・3 の最終結果も、同じ 10 列にして突き合わせる

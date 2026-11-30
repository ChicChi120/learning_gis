# Phase 2(PyQGIS)の結果と Phase 1 との突き合わせ

Phase 1(QGIS GUI)の正解(docs/phase1-results.md)と比べた結果。**すべての段階で、件数・CRS・面積合計・列の合計が Phase 1 と完全に一致した(相対誤差 0)。**

- スクリプト: scripts/phase2_pyqgis.py(処理)、scripts/compare_phase1_phase2.py(最終結果の突き合わせ)
- 出力: data/processed/pyqgis/(Phase 1 の正解のファイルは上書きしていない)
- 実行環境: QGIS 3.44.15 LTR 同梱の Python 3.12.11(.venv とは別物)
- 実行コマンド(プロジェクトのルートで):
  `PROJ_DATA=/Applications/QGIS.app/Contents/Resources/qgis/proj GDAL_DATA=/Applications/QGIS.app/Contents/Resources/qgis/gdal QT_QPA_PLATFORM=offscreen /Applications/QGIS.app/Contents/MacOS/python scripts/<スクリプト名>.py`
- 確認日: 2026-11-30(両スクリプトとも終了コード 0)

## 1. 段階ごとの結果(scripts/phase2_pyqgis.py の report())

比較相手が「ファイル」の段階は data/processed/<名前>.gpkg と直接比べた。「件数」の段階は Phase 1 でも一時レイヤだったため、書き写した件数と比べた。

| Phase 1 の手順 | 出力(data/processed/pyqgis/) | 比較相手 | 地物数 | 面積合計など(Phase 2 = Phase 1) | 結果 |
|---|---|---|---|---|---|
| ③-1 | substation_points_6675.gpkg | ファイル | 18 | — | OK |
| ③-2 | (一時)N03 の再投影 | 件数 | 1,033 | — | OK |
| ③-2 | (一時)所属未定地を除外 | 件数 | 1,031 | — | OK |
| ③-2 | n03_municipalities_6675.gpkg | ファイル | 69 | 5,169,092,764.698 m² | OK |
| ③-4 A | polygon_6675.gpkg | ファイル | 230 | 1,928,451.731 m² | OK |
| ③-4 B | polygon_points_6675.gpkg | ファイル | 230 | — | OK |
| ③-4 C | merged_6675.gpkg | ファイル | 248 | — | OK |
| ③-4 D | substations_6675.gpkg | ファイル | 228 | — | OK |
| ④-2 | n03_substation_count_6675.gpkg | ファイル | 69 | NUMPOINTS の合計 228 | OK |
| ⑤-2 C | substation_buffer10km_6675.gpkg | ファイル | 228 | 70,455,874,717.488 m²(1 つ 309,016,994 m²) | OK |
| ⑤-2 E | substation_buffer10km_dissolved_6675.gpkg | ファイル | 1 | 7,291,783,627.094 m² | OK |
| ⑤-3 A | (一時)muni_area | 件数 | 69 | — | OK |
| ⑤-3 B | (一時)muni_buffer_intersection | 件数 | 69 | — | OK |
| ⑤-3 D | (一時)covered | 件数 | 69 | — | OK |
| ⑤-3 F | n03_coverage_6675.gpkg | ファイル | 69 | 面積 4,984,168,833.306 m² / muni_area_m2 の合計 5,169,092,764.698364 / covered_m2 の合計 4,984,168,833.306399 | OK |
| ⑥-3 | **n03_coverage_clean_6675.gpkg**(最終結果) | ファイル | 69 | 面積・NUMPOINTS・covered_m2 の合計が一致。列名(fid を含む 11 個)も一致 | OK |

その他の確認値:
- NUMPOINTS = 0 の市区町村: 12 件 / 豊橋市(23201)の NUMPOINTS: 17(double 型のため 17.0 と表示)
- cover_ratio: 最小 0.804792 / 最大 1.000000 / 県全体のカバー率 0.9642

## 2. 最終結果の突き合わせ(scripts/compare_phase1_phase2.py)

data/processed/n03_coverage_clean_6675.gpkg(Phase 1)と data/processed/pyqgis/n03_coverage_clean_6675.gpkg(Phase 2)を、N03_007 をキーにして 1 対 1 で比べた。

| 項目 | Phase 1 | Phase 2 | 差 | 突合の目安 |
|---|---|---|---|---|
| CRS | EPSG:6675 | EPSG:6675 | — | 一致 |
| 地物数 | 69 | 69 | 0 | 完全一致 → OK |
| 面積合計 | 4,984,168,833.306 m² | 4,984,168,833.306 m² | 相対誤差 0 | 0.1% 未満 → OK |
| 片方にしかない N03_007 | — | — | なし | — |
| cover_ratio の差(N03_007 ごと) | — | — | 最大 0、差が 0 でない市区町村 0 件 | — |

## 3. わかったこと

- **完全一致した理由**: 同じ QGIS(3.44.15)の同じアルゴリズムを、同じ入力・同じ設定・同じ順番で動かしたため。小数の計算でも丸め方まで同じになり、`==` で一致した。Phase 3(GeoPandas)では、GEOS のバージョンや合計の取り方が変わるため、`==` ではなく相対誤差(0.1% 未満)で比べる
- **GUI の初期値もスクリプトに書く**: バッファの SEGMENTS = 5 など、GUI で初期値のままだった設定も明示した。バッファの面積は距離だけでなく分割数でも決まる(分割数を増やすと、面積は円に下から近づく)
- **行の順番ではなくキーで対応させる**: 行の順番は処理によって変わりうる(GeoPandas の dissolve・sjoin・overlay など)。キー(N03_007)の重複がないことを確かめてから、1 対 1 で比べる。合計だけでは、行ごとのずれが打ち消し合って見えなくなるため、差の絶対値の最大も見る
- **fid**: GeoPackage は行の主キー fid を必ず持つ。QGIS は fid を属性の 1 列として見せる(11 個)が、GeoPandas(pyogrio)は初期設定では列に入れない(10 列)。列は数ではなく列名で比べる
- **平面と楕円体の面積**: 豊橋市(23201)で `area($geometry)`・`geometry().area()`・保存された muni_area_m2 は同じ 261,997,361.389 m²。楕円体 GRS80 では 262,046,510.524 m² で 1.88e-4 大きい(縮尺係数 0.9999² ≈ 0.9998。原点の経線から東へ約 20 km のため 2e-4 より少し小さい)。どの市区町村でも同じ向きにずれるため、3 フェーズとも平面の面積で統一する
- **cover_ratio はちょうど 1 にならないことがある**: 豊橋市は全体がバッファに覆われているが、交差の丸め誤差のため 0.9999999999999994

## 4. 記録についての注記

- docs/phase1-results.md のバッファの面積合計は、以前は丸めた 1 つの面積 309,016,994 m² に 228 を掛けた「70,455,874,632 m²」だった。ファイルの実際の合計は 70,455,874,717.488 m²(1 つの面積は小数点以下も持つ)のため、11/30 に訂正した。Phase 1 と Phase 2 のファイル同士は一致しているため、突き合わせには影響しない
- polygon_6675 の面積合計 1,928,451.731 m² は、Phase 1 では未記録だったため、11/30 に docs/phase1-results.md に追記した

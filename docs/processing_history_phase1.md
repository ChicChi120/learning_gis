# Phase 1 の処理手順(プロセッシング履歴より)

QGIS 3.44.15 の「プロセッシング」→「履歴」から、ファイルの作成につながった処理だけを実行順に並べた。

- 選択系の処理(位置による選択・式による選択)は確認用なので省いた
- パスはプロジェクトのルート(learning_gis/)からの相対パスに書き換えた
- `<一時レイヤ: …>` は、履歴では `memory://...` と書かれている一時レイヤ(直前の処理の出力)
- **【手作業】** は履歴に残らない操作(一時レイヤをレイヤパネルで「エクスポート」→「地物の保存」でファイルにした操作)
- 再投影の `OPERATION` は、JGD2011(EPSG:6668)/ WGS 84(EPSG:4326)から EPSG:6675 への変換方法。Phase 2 では、同じ変換になるかを確かめる

## ③-1 変電所の点を再投影(11/2)

```python
processing.run("native:reprojectlayer", {'INPUT':'data/raw/osm_substation_aichi_20261029.geojson|geometrytype=Point','TARGET_CRS':QgsCoordinateReferenceSystem('EPSG:6675'),'CONVERT_CURVED_GEOMETRIES':False,'OPERATION':'+proj=pipeline +step +proj=unitconvert +xy_in=deg +xy_out=rad +step +proj=tmerc +lat_0=36 +lon_0=137.166666666667 +k=0.9999 +x_0=0 +y_0=0 +ellps=GRS80','OUTPUT':'TEMPORARY_OUTPUT'})
```

**【手作業】** 出力の一時レイヤを data/processed/substation_points_6675.gpkg に保存(18 件)

## ③-2 市区町村を作る(11/3)

再投影(N03)

```python
processing.run("native:reprojectlayer", {'INPUT':'data/raw/N03-20260101_23_GML/N03-20260101_23.shp','TARGET_CRS':QgsCoordinateReferenceSystem('EPSG:6675'),'CONVERT_CURVED_GEOMETRIES':False,'OPERATION':'+proj=pipeline +step +proj=unitconvert +xy_in=deg +xy_out=rad +step +proj=tmerc +lat_0=36 +lon_0=137.166666666667 +k=0.9999 +x_0=0 +y_0=0 +ellps=GRS80','OUTPUT':'TEMPORARY_OUTPUT'})
```

所属未定地を除外

```python
processing.run("native:extractbyexpression", {'INPUT':'<一時レイヤ: N03 の再投影の出力>','EXPRESSION':'"N03_007" <> \'23000\'\n','OUTPUT':'TEMPORARY_OUTPUT'})
```

N03_007 で融合 → data/processed/n03_municipalities_6675.gpkg(69 件)

```python
processing.run("native:dissolve", {'INPUT':'<一時レイヤ: 所属未定地を除外した出力>','FIELD':['N03_007'],'SEPARATE_DISJOINT':False,'OUTPUT':'data/processed/n03_municipalities_6675.gpkg'})
```

## ③-4 変電所の点レイヤを作る(11/5)

A. 変電所の面を再投影

```python
processing.run("native:reprojectlayer", {'INPUT':'data/raw/osm_substation_aichi_20261029.geojson|geometrytype=Polygon','TARGET_CRS':QgsCoordinateReferenceSystem('EPSG:6675'),'CONVERT_CURVED_GEOMETRIES':False,'OPERATION':'+proj=pipeline +step +proj=unitconvert +xy_in=deg +xy_out=rad +step +proj=tmerc +lat_0=36 +lon_0=137.166666666667 +k=0.9999 +x_0=0 +y_0=0 +ellps=GRS80','OUTPUT':'TEMPORARY_OUTPUT'})
```

**【手作業】** 出力の一時レイヤを data/processed/polygon_6675.gpkg に保存(230 件、GPKG 内のレイヤ名は `p`)

B. 内部保証点(パーツごとに作成しない)

```python
processing.run("native:pointonsurface", {'INPUT':'data/processed/polygon_6675.gpkg|layername=p','ALL_PARTS':False,'OUTPUT':'TEMPORARY_OUTPUT'})
```

**【手作業】** 出力の一時レイヤを data/processed/polygon_points_6675.gpkg に保存(230 件)

C. ③-1 の点とマージ

```python
processing.run("native:mergevectorlayers", {'LAYERS':['data/processed/polygon_points_6675.gpkg|layername=polygon_points_6675','data/processed/substation_points_6675.gpkg|layername=substation_points_6675'],'CRS':QgsCoordinateReferenceSystem('EPSG:6675'),'OUTPUT':'TEMPORARY_OUTPUT','ADD_SOURCE_FIELDS':True})
```

**【手作業】** 出力の一時レイヤを data/processed/merged_6675.gpkg に保存(248 件)

D. 式による抽出で除外 → data/processed/substations_6675.gpkg(228 件)

```python
processing.run("native:extractbyexpression", {'INPUT':'data/processed/merged_6675.gpkg|layername=merged_6675','EXPRESSION':'"id" NOT IN (\'node/1551659855\', \'way/566534529\') AND coalesce("substation", \'\') <> \'traction\' AND coalesce("disused", \'\') <> \'yes\'\n','OUTPUT':'data/processed/substations_6675.gpkg'})
```

## ④-2 市区町村ごとに変電所を数える(11/10)

→ data/processed/n03_substation_count_6675.gpkg(69 件、NUMPOINTS の合計 228)

```python
processing.run("native:countpointsinpolygon", {'POLYGONS':'data/processed/n03_municipalities_6675.gpkg','POINTS':'data/processed/substations_6675.gpkg','WEIGHT':'','CLASSFIELD':'','FIELD':'NUMPOINTS','OUTPUT':'data/processed/n03_substation_count_6675.gpkg'})
```

## ⑤-2 バッファを作り、重なりを統合する(11/17)

C. バッファ → data/processed/substation_buffer10km_6675.gpkg(228 件)

```python
processing.run("native:buffer", {'INPUT':'data/processed/substations_6675.gpkg','DISTANCE':10000,'SEGMENTS':5,'END_CAP_STYLE':0,'JOIN_STYLE':0,'MITER_LIMIT':2,'DISSOLVE':False,'SEPARATE_DISJOINT':False,'OUTPUT':'data/processed/substation_buffer10km_6675.gpkg'})
```

E. 融合(基準属性なし)→ data/processed/substation_buffer10km_dissolved_6675.gpkg(1 件)

```python
processing.run("native:dissolve", {'INPUT':'data/processed/substation_buffer10km_6675.gpkg','FIELD':[],'SEPARATE_DISJOINT':False,'OUTPUT':'data/processed/substation_buffer10km_dissolved_6675.gpkg'})
```

## ⑤-3 市区町村と交差し、カバー率を計算する(11/17)

A. 市区町村の面積を追加(出力はレイヤ名 muni_area に変更)

```python
processing.run("native:fieldcalculator", {'INPUT':'data/processed/n03_substation_count_6675.gpkg','FIELD_NAME':'muni_area_m2','FIELD_TYPE':0,'FIELD_LENGTH':0,'FIELD_PRECISION':0,'FORMULA':'area($geometry)','OUTPUT':'TEMPORARY_OUTPUT'})
```

B. 交差(出力はレイヤ名 muni_buffer_intersection に変更、69 件)

```python
processing.run("native:intersection", {'INPUT':'<一時レイヤ: muni_area>','OVERLAY':'data/processed/substation_buffer10km_dissolved_6675.gpkg','INPUT_FIELDS':[],'OVERLAY_FIELDS':[],'OVERLAY_FIELDS_PREFIX':'','OUTPUT':'TEMPORARY_OUTPUT','GRID_SIZE':None})
```

D. 覆われた面積を追加(出力はレイヤ名 covered に変更)

```python
processing.run("native:fieldcalculator", {'INPUT':'<一時レイヤ: muni_buffer_intersection>','FIELD_NAME':'covered_m2','FIELD_TYPE':0,'FIELD_LENGTH':0,'FIELD_PRECISION':0,'FORMULA':'area($geometry)','OUTPUT':'TEMPORARY_OUTPUT'})
```

D・F. カバー率を追加 → data/processed/n03_coverage_6675.gpkg(69 件)

```python
processing.run("native:fieldcalculator", {'INPUT':'<一時レイヤ: covered>','FIELD_NAME':'cover_ratio','FIELD_TYPE':0,'FIELD_LENGTH':0,'FIELD_PRECISION':0,'FORMULA':'"covered_m2" / "muni_area_m2"','OUTPUT':'data/processed/n03_coverage_6675.gpkg'})
```

## ⑥-3 必要な列だけを残す(11/18)

OSM 由来の 48 列(融合したバッファ側の、変電所 1 か所分の属性)を除き、10 列を残す → data/processed/n03_coverage_clean_6675.gpkg(69 件)

```python
processing.run("native:retainfields", {'INPUT':'data/processed/n03_coverage_6675.gpkg','FIELDS':['N03_001','N03_002','N03_003','N03_004','N03_005','N03_007','NUMPOINTS','muni_area_m2','covered_m2','cover_ratio'],'OUTPUT':'data/processed/n03_coverage_clean_6675.gpkg'})
```

## 設定値のメモ
- `FIELD_TYPE: 0` は小数(Double)。`FIELD_LENGTH: 0` / `FIELD_PRECISION: 0` は桁数の指定なしで、値は丸められていない
- バッファの `END_CAP_STYLE: 0` / `JOIN_STYLE: 0` は初期値(丸)。点のバッファで終端キャップを丸以外にすると円にならないため、Phase 2・3 でも丸にする
- 交差の `INPUT_FIELDS: []` / `OVERLAY_FIELDS: []` は「すべての列を残す」。このため、n03_coverage_6675 に融合したバッファ側の OSM の列が入った(⑥-3 で n03_coverage_clean_6675 を作って除いた)

---
name: qgis-to-geopandas
description: QGIS で行った処理(バッファ、空間結合、クリップ等)を GeoPandas で再現し、QGIS の結果と件数・面積で突き合わせる。Phase 3 のノートブック作成時や、結果が QGIS と合わないときに使う。
---

# QGIS → GeoPandas 再現と突合

## 手順
1. docs/processing_history_phase1.md(Phase 1 の処理履歴)で、使ったアルゴリズムと入力パラメータを確認する。
2. 下表で対応する GeoPandas の処理を選び、ノートブックに 1 処理 = 1 セルで書く。
3. 各セルの直後に、件数(と面積)を表示する。
4. 正解の値は docs/phase1-results.md にある。QGIS の出力(`data/processed/*.gpkg`)を読み込み、`compare()` で突き合わせる。
5. GeoPandas の出力は `data/processed/geopandas/` に出し、Phase 1 の正解のファイルは上書きしない。

## 対応表(geopandas 1.2.0 / shapely 2.2.0 で確認)
| QGIS アルゴリズム | GeoPandas | 注意 |
|---|---|---|
| `native:reprojectlayer` | `gdf.to_crs("EPSG:6675")` | |
| `native:extractbyexpression` | `gdf[gdf["col"] != v]` / `gdf.query(...)` | NULL の扱いが QGIS と逆(下記) |
| `native:dissolve`(基準属性あり) | `gdf.dissolve(by="col")` | 属性は各グループの先頭行(`aggfunc="first"`) |
| `native:dissolve`(基準属性なし) | `gdf.dissolve()` または `gdf.union_all()` | `union_all()` は属性を持たない 1 つのジオメトリを返す |
| `native:pointonsurface` | `gdf.representative_point()` | MultiPolygon でもパーツごとに分けず 1 点(QGIS の `ALL_PARTS: False` と同じ) |
| `native:mergevectorlayers` | `pd.concat([a, b], ignore_index=True)` | CRS を揃えてから。QGIS の `layer` / `path` 列は付かない |
| `native:buffer` | `gdf.buffer(10000, quad_segs=5)` | `quad_segs` を省くと初期値 16 で面積が約 1.5% 大きくなる。`resolution` は非推奨 |
| `native:countpointsinpolygon` | `sjoin` → `groupby(...).size()` → 全市区町村に `reindex` して 0 で埋める | 0 件の市区町村は sjoin の結果に出てこない |
| `native:joinattributesbylocation` | `gpd.sjoin(left, right, how="left", predicate="intersects")` | |
| `native:clip` | `gpd.clip(gdf, mask)` | |
| `native:intersection` | `gpd.overlay(a, b, how="intersection")` | 両方の列が残る。必要な列に絞ってから overlay する |
| `native:fieldcalculator` | `gdf.assign(new=...)` | `area($geometry)` は `gdf.area`(平面上の面積)に当たる |
| `native:retainfields` | `gdf[[...必要な列..., "geometry"]]` | |

### NULL の扱いの違い
- QGIS: `"substation" <> 'traction'` は NULL の行で NULL になり、抽出から**落ちる**。残すには `coalesce("substation", '')` が必要だった
- pandas: `gdf["substation"] != "traction"` は NaN の行で True になり、**残る**。QGIS の coalesce ありの式と同じ結果になる
- 逆に `==` で残すものを指定すると NaN の行は落ちる。件数で確かめる

## 突合コード
```python
import geopandas as gpd

def compare(name, gdf_gp, qgis_path, layer=None, tol=1e-3):
    q = gpd.read_file(qgis_path, layer=layer)
    assert q.crs == gdf_gp.crs, f"CRS が不一致: QGIS={q.crs} GeoPandas={gdf_gp.crs}"
    print(f"[{name}] count  QGIS={len(q)}  GeoPandas={len(gdf_gp)}")
    assert len(q) == len(gdf_gp), "件数が不一致"
    if q.geom_type.str.contains("Polygon").all():
        aq, ag = q.area.sum(), gdf_gp.area.sum()
        rel = abs(ag - aq) / aq
        print(f"[{name}] area   QGIS={aq:,.1f}  GeoPandas={ag:,.1f}  rel={rel:.2e}")
        assert rel < tol, "面積が許容誤差を超過"
```
- CRS は `to_crs` で黙って揃えず、一致しているかを確かめる(揃っていないこと自体が手順の誤りの手がかりになる)

## 不一致のときの確認順
1. CRS が揃っているか(`crs-check` を使う)
2. バッファの分割数: QGIS の既定は 5 → `quad_segs=5` に合わせる
3. `sjoin` の `predicate`: 境界上の点で `intersects` と `within` の結果が変わる。1 対多で件数が増えていないかも確認する
4. 抽出条件の NULL の扱い(上記)
5. 不正ジオメトリ: `gdf.is_valid.all()`、必要なら `make_valid()`
6. 文字化け: Shapefile に .cpg がないときは `encoding="cp932"` が必要なことがある(今回の N03 は .cpg があり、指定なしで読める)
7. QGIS 側の選択地物のみ処理していないか(「選択地物のみ」オプション)

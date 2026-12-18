# Phase 4 ワークフロー（再エネ接続候補の初期アセスメント）

> このファイルは Phase 4 の**実行手順書（Runbook）**です。
> 何を・なぜ作るかは `docs/phase4-plan.md`、環境や一般ルールは `CLAUDE.md` を参照してください。
> このファイルは下書きです。運用しながら更新します。

## 1. 目的とゴール

太陽光発電所（点）から最寄りの送電線（線）・変電所（点）までの距離を計算し、
系統の空き容量（属性）と組み合わせて、**接続候補の優先順位を説明できる**デモを作る。

- 聞き手: エネルギー関係の職場の同僚（GIS の基本知識あり）
- 発表: 10 分程度のスライド。地図と散布図を中心にする
- 分析の流れ: 課題 → データ → 分析 → 結果 → 限界 → 次の一手

### 完成の定義（Definition of Done）

1. 太陽光発電所ごとに「最寄り送電線までの距離」「最寄り変電所までの距離」が出ている
2. 架空の系統空き容量（MVA）が属性として結合され、候補の優先順位が説明できる
3. 主要な距離を QGIS または手計算で検算し、記録が残っている
4. 地図（Folium）と散布図（距離 × 空き容量）が出力されている
5. 出典・ライセンス・架空データであることが明記されている
6. 10 分のスライド構成に沿って通しで説明できる

## 2. 入出力とファイル配置

| 種別 | パス（例） | 備考 |
|---|---|---|
| 入力（OSM 送電線） | `data/raw/osm_power_line_aichi_YYYYMMDD.geojson` | Overpass Turbo で取得。`power=line` 等 |
| 入力（OSM 太陽光） | `data/raw/osm_solar_aichi_YYYYMMDD.geojson` | `power=plant` + `plant:source=solar` など |
| 入力（架空の空き容量） | `data/processed/phase4/dummy_grid_capacity.csv` | 実在の系統情報ではない。分析用に生成する。列は下記 |
| 中間生成物 | `data/processed/phase4/*.gpkg` | EPSG:6675 |
| 分析ノートブック | `notebooks/phase4_renewable_grid.ipynb` | 1 処理 = 1 セル |
| 地図 | `data/processed/phase4/map_*.html` | Folium。表示は EPSG:4326 |
| 図 | `data/processed/phase4/fig_*.png` | 散布図など |
| スライド | `docs/phase4-slides.md` など | 必要になったら作成 |

### 架空の空き容量 CSV（案）

| 列名 | 型 | 説明 |
|---|---|---|
| `line_id` | str | 送電線または系統の識別子（OSM の `osm_id` と対応づける） |
| `voltage_kv` | int | 電圧クラス（例: 66, 154, 275） |
| `capacity_mva` | float | 空き容量（架空値） |
| `note` | str | 補足（架空であることの注記など） |

※ 実在の系統空き容量マップは出典としてスライドで紹介するにとどめ、
　 分析用データは架空値であることを明示する。

## 3. 環境

```bash
source .venv/bin/activate
jupyter lab
```

- Python: `.venv`（QGIS 同梱の Python とは別）
- 主要パッケージ: geopandas, shapely, pyproj, folium, matplotlib, jupyter
- 距離計算は **EPSG:6675**（愛知県の平面直角座標系、単位 m）
- Folium 表示は **EPSG:4326**
- 新しい API は公式ドキュメント（Context7 MCP）で確認してから使う

## 4. 手順

### Step 0. 前提の確認

- [ ] `docs/phase4-plan.md` の D-1〜D-3 を読む
- [ ] 対象範囲（愛知県のみ / 周辺県を含む）を決める
- [ ] 対象とする送電線タグを決める（`power=line` を基本。`cable` / `minor_line` の扱いを記録）
- [ ] 太陽光発電所の抽出条件を決める（`power=plant` + `plant:source=solar` など）

### Step 1. データ取得

1. Overpass Turbo で送電線を取得する（`power=line` など）。
2. 太陽光発電所を取得する（`power=plant` / `plant:source=solar`）。
3. `docs/data_sources.md` に以下を記録する。
   - 提供者、取得方法、クエリ、取得日時（`timestamp_osm_base`）、ファイル名、ライセンス、CRS
4. `data/raw/` は**読み取り専用**。取得したファイルは上書きしない。
5. 架空の空き容量 CSV を作成し、**架空データであること**をファイル内と `data_sources.md` に明記する。`data/raw/` ではなく `data/processed/phase4/` に置く。

> 国土数値情報など利用規約の同意が必要なデータは自動ダウンロードしない。
> 必要な場合はユーザーに `data/raw/` へ配置してもらう。

### Step 2. データ確認（ノートブックの最初）

1 セル = 1 確認。以下を出力して記録する。

- [ ] `.crs`（読込直後）
- [ ] 件数、ジオメトリ型（Point / LineString / MultiLineString）
- [ ] 属性の欠損（`voltage`、`plant:source` など）
- [ ] 範囲（`total_bounds`）
- [ ] 無効ジオメトリの有無（`is_valid`）
- [ ] 送電線のタグ内訳（`power` の値ごとの件数）

### Step 3. 前処理

- [ ] 対象タグでフィルタする
- [ ] EPSG:6675 に再投影する
- [ ] 必要なら `explode()` で MultiLineString を LineString に分ける
- [ ] 変電所（点）を必要に応じて準備する（Phase 1 の `data/processed/substations_6675.gpkg` を再利用可）
- [ ] 太陽光発電所を点として準備する

### Step 4. 最近傍検索と点と線の距離

- [ ] 太陽光発電所ごとに最寄り送電線を探す（`sjoin_nearest` または `sindex.nearest`）
- [ ] 距離を計算する（EPSG:6675 の `distance`）
- [ ] 同様に最寄り変電所までの距離を計算する
- [ ] 結果を太陽光発電所の属性として保持する
- [ ] 距離の単位が m であることを確認する

```python
# 例（API の仕様は公式ドキュメントで確認する）
solar_nearest_line = gpd.sjoin_nearest(
    solar_6675, line_6675, how="left", distance_col="dist_line_m"
)
```

### Step 5. 空き容量の結合と優先順位

- [ ] 最寄り送電線の `osm_id` をキーに、架空の空き容量 CSV を `merge` する
- [ ] 距離と空き容量の 2 軸で候補を分類する（例）
  - 距離が近い × 空き容量あり → 優先候補
  - 距離が近い × 空き容量ゼロ → 要確認（接続不可の可能性）
  - 距離が遠い × 空き容量あり → 将来候補
- [ ] 分類結果を表にまとめる（`data/processed/phase4/candidates.csv` など）

### Step 6. 可視化

- [ ] 散布図（x = 距離、y = 空き容量、色 = 分類）を PNG で保存
- [ ] Folium 地図に太陽光発電所・送電線・変電所を表示
- [ ] 候補を色分けし、凡例を付ける
- [ ] 地図は EPSG:4326 に変換してから表示する

### Step 7. 検算

- [ ] 主要な距離を QGIS の測定ツールで確認する
- [ ] 小さな範囲で手計算または目視と照合する
- [ ] 最近傍検索の結果を、一定半径（例: 5 km）内の手動カウントと比較する
- [ ] 無効ジオメトリ・自己交差が結果に影響していないか確認する
- [ ] 件数と距離の代表値を `docs/learning-log.md` に記録する

### Step 8. 仕上げとスライド

- [ ] 出典（OSM / 架空データ）とライセンスをスライドに記載する
- [ ] 直線距離であること、架空データであること、OSM の網羅性・タグ欠損を限界として記載する
- [ ] 次の一手（グラフ化、災害リスク、N-1 制約など）を記載する
- [ ] 10 分で通しリハーサルする

## 5. スライド構成（10 分）

| # | 時間 | 内容 |
|---|---|---|
| 1 | 1 分 | 課題: 距離と空き容量の二重制約 |
| 2 | 1 分 | データ: OSM（点・線）＋ 架空の空き容量 |
| 3 | 3 分 | 分析: 最近傍検索 → 点と線の距離 → 属性結合 |
| 4 | 3 分 | 結果: 距離 × 空き容量の散布図と地図 |
| 5 | 1 分 | 限界: 直線距離・架空データ・OSM の網羅性 |
| 6 | 1 分 | 次の一手: グラフ化、災害リスク、N-1 制約 |

## 6. 注意点・よくある落とし穴

- 距離は**直線距離**であり、実際の接続経路（用地・道路・既設ケーブル）とは異なる
- 空き容量は**架空値**。実在の系統情報と混同しない
- OSM の送電線は網羅性が完全ではなく、`voltage` タグも欠損がある
- `sjoin_nearest` は CRS が地理座標系だと度で距離を返すため、必ず EPSG:6675 で行う
- MultiLineString を `explode()` しないと、距離の対応が1対多になり解釈がぶれる
- 無効ジオメトリは最近傍検索の前に `make_valid` などで補正する
- 同じ変電所が点と面の両方で登録されている場合がある（Phase 1 の知見を再利用）

## 7. チェックリスト

- [ ] CRS を明示した（EPSG:6675 / EPSG:4326）
- [ ] `data/raw/` を変更していない
- [ ] `docs/data_sources.md` を更新した
- [ ] 架空データであることを明記した
- [ ] 主要な値を QGIS で検算した
- [ ] スライドの時間配分を確認した
- [ ] `docs/learning-log.md` に記録した

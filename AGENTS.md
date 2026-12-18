# AGENTS.md

このリポジトリで作業するエージェント向けの指示です。
**最初に必ず以下を読んでください。**

1. `CLAUDE.md` — 学習プロジェクト全体の環境・ディレクトリ・一般ルール
2. `docs/phase4-workflow.md` — Phase 4 の実行手順（Runbook）
3. `docs/phase4-plan.md` — Phase 4 の目的・問い・スライド構成

## 適用範囲と優先順位

- `CLAUDE.md` は Phase 1〜3 を前提に書かれていますが、**環境・データ取扱い・CRS・検算などの一般ルールは引き続き有効**です。
- Phase 4 固有の進め方については `docs/phase4-workflow.md` を優先してください。
- 指示が衝突する場合は、安全・データ保全（`data/raw/` を変更しない等）に関するルールを最優先し、次に Phase 4 のワークフローに従ってください。

## Phase 4 の作業原則

- 分析は `notebooks/phase4_renewable_grid.ipynb` で、**1 処理 = 1 セル**を基本にする
- 距離・面積は **EPSG:6675**、Web 表示（Folium）は **EPSG:4326** で扱う
- 距離は点と線の**直線距離**であることを常に明記する
- 系統の空き容量は**架空データ**として扱い、実在の系統情報と混同しない
- 主要な結果は **QGIS または手計算で検算**し、代表値を `docs/learning-log.md` に記録する
- データの出典・取得日・ライセンス・クエリを `docs/data_sources.md` に記録する

## 禁止・注意事項

- `data/raw/` のファイルを編集・上書き・削除しない
- 国土数値情報など利用規約の同意が必要なデータを自動ダウンロードしない
- 実在の系統空き容量データを無断で再配布しない
- ユーザーの明示的な指示なく、Phase 1〜3 の成果物や設定を変更しない
- 新しく学ぶ概念は 2〜3 個に絞る（Phase 4 では「最近傍検索」「点と線の距離」「属性との結合」）

## 成果物の置き場所

| 種類 | 場所 |
|---|---|
| 中間生成物（GPKG） | `data/processed/phase4/` |
| ノートブック | `notebooks/phase4_renewable_grid.ipynb` |
| 地図・図 | `data/processed/phase4/` |
| 出典・ライセンス | `docs/data_sources.md` |
| 学習記録 | `docs/learning-log.md` |
| スライド | `docs/phase4-slides.md`（作成する場合） |

## 完了時の確認

- [ ] `docs/phase4-workflow.md` のチェックリストを満たした
- [ ] 出典とライセンスを記載した
- [ ] 架空データであることを明記した
- [ ] 検算結果を記録した
- [ ] `docs/learning-log.md` を更新した

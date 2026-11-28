---
name: pyqgis-standalone
description: VSCode やターミナルから、QGIS を起動せずに PyQGIS スクリプトを実行する。Phase 2 で scripts/ 配下のスクリプトを作る・動かすときに使う。
---

# PyQGIS スクリプト(スタンドアロン実行)

## 前提
- PyQGIS は QGIS.app 同梱の Python で動かす。`.venv` の Python では `import qgis` できない
- アプリ名・バージョン・同梱 Python の場所は QGIS の版で変わる。**最初に確認する**
  ```bash
  ls /Applications | grep -i qgis
  defaults read /Applications/QGIS.app/Contents/Info.plist CFBundleShortVersionString
  /Applications/QGIS.app/Contents/MacOS/python --version
  ```
- 2026-11-18 時点の環境: QGIS 3.44.15(`/Applications/QGIS.app`)、同梱 Python 3.12.11
  - 同梱 Python は `Contents/MacOS/python`(`PYTHONHOME` を設定するラッパー)。`Contents/MacOS/bin/python3` は存在しない
  - `qgis` パッケージは `PYTHONPATH` なしで import できる
  - Processing プラグインは `Contents/Resources/qgis/python/plugins` にある
- バージョン固有の API は公式ドキュメント(PyQGIS Developer Cookbook / PyQGIS API の 3.44 版)で確認する

## 実行方法
```bash
QGIS_APP=/Applications/QGIS.app
PROJ_DATA=$QGIS_APP/Contents/Resources/qgis/proj \
GDAL_DATA=$QGIS_APP/Contents/Resources/qgis/gdal \
QT_QPA_PLATFORM=offscreen \
  $QGIS_APP/Contents/MacOS/python scripts/phase2_pyqgis.py
```
- **`PROJ_DATA` は必須。** 指定しないと `Cannot find proj.db` の警告だけが出て、EPSG:6675 が無効になり、再投影は座標を変換しないまま通る(エラーで止まらない)
- `QT_QPA_PLATFORM=offscreen` は画面を開かずに動かすための設定
- `processing.run` の戻り値の `OUTPUT` は、ファイルに出力するとパスの文字列、`"TEMPORARY_OUTPUT"` に出力するとレイヤ(QgsVectorLayer)になる。レイヤはそのまま次の処理の `INPUT` に渡せる。`QgsVectorLayer(...)` で包むと TypeError になる
- 終了の前に、QgsVectorLayer を参照している変数(戻り値の辞書を含む)を `del` で消す。残ったまま `exitQgis()` すると segmentation fault になる
- プロジェクトのルート(learning_gis/)で実行する
- GUI で作業する場合は、QGIS の Python コンソール → エディタでも実行できる
- VSCode のインタープリタは `.venv` のままにし、PyQGIS スクリプトだけ上記コマンドで実行する

## スクリプトの雛形
```python
import sys
from pathlib import Path

from qgis.core import QgsApplication, QgsCoordinateReferenceSystem, QgsVectorLayer

QGIS_APP = "/Applications/QGIS.app"
ROOT = Path(__file__).resolve().parents[1]  # learning_gis/
OUT_DIR = ROOT / "data/processed/pyqgis"    # Phase 1 の正解(data/processed/ 直下)は上書きしない
OUT_DIR.mkdir(parents=True, exist_ok=True)

QgsApplication.setPrefixPath(f"{QGIS_APP}/Contents/MacOS", True)
qgs = QgsApplication([], False)
qgs.initQgis()

# PROJ_DATA の設定漏れを、誤った結果になる前に止める
assert QgsCoordinateReferenceSystem("EPSG:6675").isValid(), "EPSG:6675 が無効。PROJ_DATA を確認する"

sys.path.append(f"{QGIS_APP}/Contents/Resources/qgis/python/plugins")
import processing  # noqa: E402
from processing.core.Processing import Processing  # noqa: E402

Processing.initialize()  # 3.44 では native: のアルゴリズムもこれで使える

# --- 処理本体 ---
result = processing.run("native:buffer", {
    "INPUT": str(ROOT / "data/processed/substations_6675.gpkg"),
    "DISTANCE": 10000,
    "SEGMENTS": 5,
    "DISSOLVE": False,
    "OUTPUT": str(OUT_DIR / "substation_buffer10km_6675.gpkg"),
})
layer = QgsVectorLayer(result["OUTPUT"], "buffer", "ogr")
print("valid:", layer.isValid(), "count:", layer.featureCount(), "crs:", layer.crs().authid())

# レイヤが残ったまま exitQgis() すると、終了後に segmentation fault(終了コード 139)になる
del layer, result
qgs.exitQgis()
```

## 進め方
1. docs/processing_history_phase1.md の `processing.run(...)` を出発点にする(GUI の「プロセッシング」→「履歴」からもコピーできる)
2. 入出力パスを `ROOT` からのパスに直す(`data/raw/` へは書き込まない。出力は data/processed/pyqgis/)
3. 実行し、件数・面積合計が docs/phase1-results.md の値と一致するか確認する
4. 一致したら Phase 3 の `qgis-to-geopandas` で再現する

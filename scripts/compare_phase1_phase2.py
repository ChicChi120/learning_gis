"""Phase 2 ⑥: Phase 1(QGIS GUI)と Phase 2(PyQGIS)の最終結果を突き合わせる。

実行(プロジェクトのルートで):
PROJ_DATA=/Applications/QGIS.app/Contents/Resources/qgis/proj \
GDAL_DATA=/Applications/QGIS.app/Contents/Resources/qgis/gdal \
QT_QPA_PLATFORM=offscreen \
/Applications/QGIS.app/Contents/MacOS/python scripts/compare_phase1_phase2.py
"""
from pathlib import Path

from qgis.core import QgsApplication, QgsCoordinateReferenceSystem, QgsVectorLayer

QGIS_APP = "/Applications/QGIS.app"
ROOT = Path(__file__).resolve().parents[1]  # learning_gis/
PHASE1 = ROOT / "data/processed/n03_coverage_clean_6675.gpkg"         # 正解(QGIS GUI)
PHASE2 = ROOT / "data/processed/pyqgis/n03_coverage_clean_6675.gpkg"  # PyQGIS
KEY = "N03_007"   # 突き合わせのキー(名前ではなくコード)
AREA_TOL = 1e-3   # 面積合計: 相対誤差 0.1% 未満(CLAUDE.md)

QgsApplication.setPrefixPath(f"{QGIS_APP}/Contents/MacOS", True)
qgs = QgsApplication([], False)
qgs.initQgis()
assert QgsCoordinateReferenceSystem("EPSG:6675").isValid(), "EPSG:6675 が無効。PROJ_DATA を確認する"


def by_key(layer):
    """{N03_007: 地物} の辞書を作る。キーが重複していたら止める(1 対 1 で比べる前提)。"""
    rows = {}
    for f in layer.getFeatures():
        k = f[KEY]
        assert k not in rows, f"{KEY} が重複: {k}"
        rows[k] = f
    return rows


def main():
    p1 = QgsVectorLayer(str(PHASE1), "phase1", "ogr")
    p2 = QgsVectorLayer(str(PHASE2), "phase2", "ogr")
    assert p1.isValid() and p2.isValid(), "ファイルを開けない"

    # 1. 全体
    print(f"CRS : Phase 1 = {p1.crs().authid()} / Phase 2 = {p2.crs().authid()}")
    print(f"件数: Phase 1 = {p1.featureCount()} / Phase 2 = {p2.featureCount()}"
          f" → {'OK' if p1.featureCount() == p2.featureCount() else 'NG'}")

    r1, r2 = by_key(p1), by_key(p2)
    a1 = sum(f.geometry().area() for f in r1.values())
    a2 = sum(f.geometry().area() for f in r2.values())
    rel = abs(a2 - a1) / a1
    print(f"面積合計: Phase 1 = {a1:,.3f} / Phase 2 = {a2:,.3f}(相対誤差 {rel:.2e})"
          f" → {'OK' if rel < AREA_TOL else 'NG'}")

    # 2. キーの対応
    only1, only2 = sorted(set(r1) - set(r2)), sorted(set(r2) - set(r1))
    print(f"Phase 1 だけにある {KEY}: {only1}")
    print(f"Phase 2 だけにある {KEY}: {only2}")

    # 3. 行ごと(同じ N03_007 どうしで cover_ratio の差)
    diffs = [(abs(r2[k]["cover_ratio"] - r1[k]["cover_ratio"]), k) for k in r1.keys() & r2.keys()]
    d_max, k_max = max(diffs)
    print(f"cover_ratio の差の最大: {d_max:.3e}"
          f"({KEY} = {k_max}, {r1[k_max]['N03_004']} {r1[k_max]['N03_005']})")
    print(f"差が 0 でない市区町村: {sum(1 for d, _ in diffs if d != 0)} 件")


main()  # レイヤを main() の中に閉じ込める(終了時の segmentation fault 対策)
qgs.exitQgis()
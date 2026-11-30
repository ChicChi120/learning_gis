"""Phase 2: Phase 1(QGIS GUI)の処理を PyQGIS で再現する。

実行(プロジェクトのルートで):
PROJ_DATA=/Applications/QGIS.app/Contents/Resources/qgis/proj \
GDAL_DATA=/Applications/QGIS.app/Contents/Resources/qgis/gdal \
QT_QPA_PLATFORM=offscreen \
/Applications/QGIS.app/Contents/MacOS/python scripts/phase2_pyqgis.py

正解の値: docs/phase1-results.md
処理の設定: docs/processing_history_phase1.md
"""
import sys
from pathlib import Path

from qgis.core import (
    QgsApplication,
    QgsCoordinateReferenceSystem,
    QgsFeatureRequest,
    QgsVectorLayer,
    QgsWkbTypes,
    QgsDistanceArea,
    QgsExpression,
    QgsExpressionContext,
    QgsExpressionContextUtils,
    QgsProject,
)

QGIS_APP = "/Applications/QGIS.app"
ROOT = Path(__file__).resolve().parents[1]  # learning_gis/
RAW = ROOT / "data/raw"
PHASE1_DIR = ROOT / "data/processed"        # Phase 1(QGIS GUI)の正解のファイル
OUT_DIR = ROOT / "data/processed/pyqgis"    # Phase 1 の正解は上書きしない
OUT_DIR.mkdir(parents=True, exist_ok=True)

AREA_TOL = 1e-3  # 面積合計の突合の目安: 相対誤差 0.1% 未満(CLAUDE.md)

WORK_CRS = "EPSG:6675"
# Phase 1 の再投影で使われた変換(docs/processing_history_phase1.md)
OPERATION_TO_6675 = (
    "+proj=pipeline +step +proj=unitconvert +xy_in=deg +xy_out=rad "
    "+step +proj=tmerc +lat_0=36 +lon_0=137.166666666667 +k=0.9999 +x_0=0 +y_0=0 +ellps=GRS80"
)

# ============================================================
# 1. 初期化
# ============================================================
QgsApplication.setPrefixPath(f"{QGIS_APP}/Contents/MacOS", True)
qgs = QgsApplication([], False)
qgs.initQgis()

# PROJ_DATA の設定漏れを、誤った結果になる前に止める(① で確かめた「黙って失敗する」対策)
assert QgsCoordinateReferenceSystem(WORK_CRS).isValid(), f"{WORK_CRS} が無効。PROJ_DATA を確認する"

sys.path.append(f"{QGIS_APP}/Contents/Resources/qgis/python/plugins")
import processing  # noqa: E402
from processing.core.Processing import Processing  # noqa: E402

Processing.initialize()


# ============================================================
# 補助関数
# ============================================================
def as_layer(output, name):
    """processing.run の OUTPUT(パスの文字列 or QgsVectorLayer)を、レイヤとして返す。"""
    if isinstance(output, QgsVectorLayer):
        return output
    return QgsVectorLayer(output, name, "ogr")


def out(name):
    """data/processed/pyqgis/<name>.gpkg のパス(文字列)。"""
    return str(OUT_DIR / f"{name}.gpkg")


def area_sum(layer):
    """地物ごとの面積(レイヤの CRS の平面上、m²)の合計。"""
    return sum(f.geometry().area() for f in layer.getFeatures())


def field_sum(layer, field):
    """列の値の合計(NULL は除く)。"""
    return sum(f[field] for f in layer.getFeatures() if f[field] is not None)


def report(output, name, expected_count=None, sum_fields=()):
    """Phase 2 の出力を、Phase 1 の正解と比べて表示する。

    - Phase 1 に同じ名前のファイル(data/processed/<name>.gpkg)があれば、そのファイルと
      件数(完全一致)・CRS(一致)・面積合計(相対誤差 AREA_TOL 未満)・sum_fields の列の合計を比べる
    - なければ(Phase 1 でも一時レイヤだった段階)、expected_count(書き写した件数)と比べる
    """
    layer = as_layer(output, name)
    phase1_path = PHASE1_DIR / f"{name}.gpkg"
    checks = []  # (項目, Phase 2 の値, Phase 1 の値, 一致したか)

    if phase1_path.exists():
        phase1 = QgsVectorLayer(str(phase1_path), f"phase1_{name}", "ogr")
        checks.append(("件数", layer.featureCount(), phase1.featureCount(),
                       layer.featureCount() == phase1.featureCount()))
        checks.append(("CRS", layer.crs().authid(), phase1.crs().authid(),
                       layer.crs() == phase1.crs()))
        if layer.geometryType() == QgsWkbTypes.PolygonGeometry:
            a2, a1 = area_sum(layer), area_sum(phase1)
            rel = abs(a2 - a1) / a1
            checks.append(("面積合計", f"{a2:,.3f}", f"{a1:,.3f}(相対誤差 {rel:.2e})", rel < AREA_TOL))
        for field in sum_fields:
            s2, s1 = field_sum(layer, field), field_sum(phase1, field)
            checks.append((f"{field} の合計", s2, s1, s2 == s1))
        source = "Phase 1 のファイル"
    else:
        checks.append(("件数", layer.featureCount(), expected_count,
                       layer.featureCount() == expected_count))
        source = "書き写した件数"

    ok = all(c[3] for c in checks)
    print(f"[{'OK' if ok else 'NG'}] {name}(比較相手: {source})")
    for item, v2, v1, matched in checks:
        print(f"    {'  ' if matched else '×'} {item}: Phase 2 = {v2} / Phase 1 = {v1}")


# ============================================================
# 2. 処理
# ============================================================
def main():
    # --- Phase 1 ③-1: 変電所の点を再投影 ---
    points = processing.run("native:reprojectlayer", {
        "INPUT": f"{RAW / 'osm_substation_aichi_20261029.geojson'}|geometrytype=Point",
        "TARGET_CRS": QgsCoordinateReferenceSystem(WORK_CRS),
        "CONVERT_CURVED_GEOMETRIES": False,
        "OPERATION": OPERATION_TO_6675,
        "OUTPUT": out("substation_points_6675"),
    })["OUTPUT"]
    report(points, "substation_points_6675")

    # --- Phase 1 ③-2: 市区町村を作る(再投影 → 所属未定地を除外 → N03_007 で融合) ---
    n03 = processing.run("native:reprojectlayer", {
        "INPUT": str(RAW / "N03-20260101_23_GML/N03-20260101_23.shp"),
        "TARGET_CRS": QgsCoordinateReferenceSystem(WORK_CRS),
        "CONVERT_CURVED_GEOMETRIES": False,
        "OPERATION": OPERATION_TO_6675,
        "OUTPUT": "TEMPORARY_OUTPUT",
    })["OUTPUT"]
    report(n03, "(一時)N03 の再投影", 1033)

    n03_assigned = processing.run("native:extractbyexpression", {
        "INPUT": n03,
        "EXPRESSION": "\"N03_007\" <> '23000'",
        "OUTPUT": "TEMPORARY_OUTPUT",
    })["OUTPUT"]
    report(n03_assigned, "(一時)所属未定地を除外", 1031)

    municipalities = processing.run("native:dissolve", {
        "INPUT": n03_assigned,
        "FIELD": ["N03_007"],
        "SEPARATE_DISJOINT": False,
        "OUTPUT": out("n03_municipalities_6675"),
    })["OUTPUT"]
    report(municipalities, "n03_municipalities_6675")

    # --- Phase 1 ③-4: 変電所の点レイヤを作る ---
    # A. 変電所の面を再投影
    polygons = processing.run("native:reprojectlayer", {
        "INPUT": f"{RAW / 'osm_substation_aichi_20261029.geojson'}|geometrytype=Polygon",
        "TARGET_CRS": QgsCoordinateReferenceSystem(WORK_CRS),
        "CONVERT_CURVED_GEOMETRIES": False,
        "OPERATION": OPERATION_TO_6675,
        "OUTPUT": out("polygon_6675"),
    })["OUTPUT"]
    report(polygons, "polygon_6675")

    # B. 内部保証点(パーツごとに作成しない)
    polygon_points = processing.run("native:pointonsurface", {
        "INPUT": polygons,
        "ALL_PARTS": False,
        "OUTPUT": out("polygon_points_6675"),
    })["OUTPUT"]
    report(polygon_points, "polygon_points_6675")

    # C. ③-1 の点とマージ
    merged = processing.run("native:mergevectorlayers", {
        "LAYERS": [polygon_points, points],
        "CRS": QgsCoordinateReferenceSystem(WORK_CRS),
        "ADD_SOURCE_FIELDS": True,
        "OUTPUT": out("merged_6675"),
    })["OUTPUT"]
    report(merged, "merged_6675")

    # D. 式による抽出で除外
    substations = processing.run("native:extractbyexpression", {
        "INPUT": merged,
        "EXPRESSION": (
            "\"id\" NOT IN ('node/1551659855', 'way/566534529') "
            "AND coalesce(\"substation\", '') <> 'traction' "
            "AND coalesce(\"disused\", '') <> 'yes'"
        ),
        "OUTPUT": out("substations_6675"),
    })["OUTPUT"]
    report(substations, "substations_6675")

    # --- Phase 1 ④-2: 市区町村ごとに変電所を数える ---
    counts = processing.run("native:countpointsinpolygon", {
        "POLYGONS": municipalities,
        "POINTS": substations,
        "WEIGHT": "",
        "CLASSFIELD": "",
        "FIELD": "NUMPOINTS",
        "OUTPUT": out("n03_substation_count_6675"),
    })["OUTPUT"]
    report(counts, "n03_substation_count_6675", sum_fields=["NUMPOINTS"])

    # ④-1: 式で地物を絞り込む(GUI の「式による地物選択」に当たる)
    counts_layer = as_layer(counts, "n03_substation_count_6675")
    zero = list(counts_layer.getFeatures(QgsFeatureRequest().setFilterExpression('"NUMPOINTS" = 0')))
    print(f"NUMPOINTS = 0 の市区町村: {len(zero)} 件(Phase 1: 12 件)")
    toyohashi = next(counts_layer.getFeatures(QgsFeatureRequest().setFilterExpression('"N03_004" = \'豊橋市\'')))
    print(f"豊橋市の NUMPOINTS: {toyohashi['NUMPOINTS']}(Phase 1: 17)")

    # Phase1 5-2: バッファ -> 融合
    buffers = processing.run("native:buffer", {
        "INPUT": substations,
        "DISTANCE": 10000,
        "SEGMENTS": 5,
        "END_CAP_STYLE": 0,
        "JOIN_STYLE": 0,
        "MITER_LIMIT": 2,
        "DISSOLVE": False,
        "SEPARATE_DISJOINT": False,
        "OUTPUT": out("substation_buffer10km_6675"),
    })["OUTPUT"]
    report(buffers, "substation_buffer10km_6675")

    # バッファ１つの面積
    buffer_layer = as_layer(buffers, "substation_buffer10km_6675")
    areas = [f.geometry().area() for f in buffer_layer.getFeatures()]
    print(f"バッファ１つの面積：最小 {min(areas):,.0f} / 最大 {max(areas):,.0f} m^2 (Phase1: 309,016,994)")

    dissolved = processing.run("native:dissolve", {
        "INPUT": buffers,
        "FIELD": [],
        "SEPARATE_DISJOIN": False,
        "OUTPUT": out("substation_buffer10km_dissolved_6675"),
    })["OUTPUT"]
    report(dissolved, "substation_buffer10km_dissolved_6675")

        # --- Phase 1 ⑤-3: 市区町村の面積 → 交差 → 覆われた面積 → カバー率 ---
    muni_area = processing.run("native:fieldcalculator", {
        "INPUT": counts,
        "FIELD_NAME": "muni_area_m2",
        "FIELD_TYPE": 0,          # 小数(Double)
        "FIELD_LENGTH": 0,
        "FIELD_PRECISION": 0,
        "FORMULA": "area($geometry)",
        "OUTPUT": "TEMPORARY_OUTPUT",
    })["OUTPUT"]
    report(muni_area, "(一時)muni_area", 69)

    intersection = processing.run("native:intersection", {
        "INPUT": muni_area,
        "OVERLAY": dissolved,
        "INPUT_FIELDS": [],
        "OVERLAY_FIELDS": [],
        "OVERLAY_FIELDS_PREFIX": "",
        "GRID_SIZE": None,
        "OUTPUT": "TEMPORARY_OUTPUT",
    })["OUTPUT"]
    report(intersection, "(一時)muni_buffer_intersection", 69)

    covered = processing.run("native:fieldcalculator", {
        "INPUT": intersection,
        "FIELD_NAME": "covered_m2",
        "FIELD_TYPE": 0,
        "FIELD_LENGTH": 0,
        "FIELD_PRECISION": 0,
        "FORMULA": "area($geometry)",
        "OUTPUT": "TEMPORARY_OUTPUT",
    })["OUTPUT"]
    report(covered, "(一時)covered", 69)

    coverage = processing.run("native:fieldcalculator", {
        "INPUT": covered,
        "FIELD_NAME": "cover_ratio",
        "FIELD_TYPE": 0,
        "FIELD_LENGTH": 0,
        "FIELD_PRECISION": 0,
        "FORMULA": '"covered_m2" / "muni_area_m2"',
        "OUTPUT": out("n03_coverage_6675"),
    })["OUTPUT"]
    report(coverage, "n03_coverage_6675", sum_fields=["NUMPOINTS", "muni_area_m2", "covered_m2"])

    coverage_layer = as_layer(coverage, "n03_coverage_6675")
    ratios = [f["cover_ratio"] for f in coverage_layer.getFeatures()]
    total = field_sum(coverage_layer, "covered_m2") / field_sum(coverage_layer, "muni_area_m2")
    print(f"cover_ratio: 最小 {min(ratios):.6f} / 最大 {max(ratios):.6f}(Phase 1: 0.804792〜1)")
    print(f"県全体のカバー率: {total:.4f}(Phase 1: ≈ 0.964)")

    # Phase1 6-3: 必要な列だけを残す
    keep = ["N03_001", "N03_002", "N03_003", "N03_004", "N03_005", "N03_007", "NUMPOINTS", "muni_area_m2", "covered_m2", "cover_ratio"]
    clean = processing.run("native:retainfields", {
        "INPUT": coverage,
        "FIELDS": keep,
        "OUTPUT": out("n03_coverage_clean_6675"),
    })["OUTPUT"]
    report(clean, "n03_coverage_clean_6675", sum_fields=["NUMPOINTS", "covered_m2"])

    clean_layer = as_layer(clean, "n03_coverage_clean_6675")
    phase1_clean = QgsVectorLayer(str(PHASE1_DIR / "n03_coverage_clean_6675.gpkg"), "phase1_clean", "ogr")
    print(f"列名(Phase2): {clean_layer.fields().names()}")
    print(f"列名が Phase1 と同じか: {clean_layer.fields().names() == phase1_clean.fields().names()}")

    # --- ⑤-4: 面積の計算方法を比べる(豊橋市) ---
    toyo = next(clean_layer.getFeatures(
        QgsFeatureRequest().setFilterExpression('"N03_004" = \'豊橋市\'')))

    # 式を PyQGIS から評価する(GUI のフィールド計算機が中でしていること)
    ctx = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(clean_layer))
    ctx.setFeature(toyo)
    expr_area = QgsExpression("area($geometry)").evaluate(ctx)

    # 楕円体(GRS80)の上での面積
    da = QgsDistanceArea()
    da.setSourceCrs(clean_layer.crs(), QgsProject.instance().transformContext())
    da.setEllipsoid("GRS80")
    ellipsoid_area = da.measureArea(toyo.geometry())

    print(f"豊橋市 muni_area_m2(保存された値): {toyo['muni_area_m2']:,.3f}")
    print(f"豊橋市 area($geometry)          : {expr_area:,.3f}")
    print(f"豊橋市 geometry().area()        : {toyo.geometry().area():,.3f}")
    print(f"豊橋市 楕円体 GRS80             : {ellipsoid_area:,.3f}")
    print(f"平面と楕円体の相対差: {abs(ellipsoid_area - expr_area) / expr_area:.2e}")


main()  # main() が終わると、レイヤを指す変数も消える(② の segmentation fault 対策)

# ============================================================
# 3. 終了
# ============================================================
qgs.exitQgis()

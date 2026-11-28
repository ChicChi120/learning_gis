"""Phase 2 ①: PyQGIS の実行環境を確かめる。

実行(プロジェクトのルートで):
    PROJ_DATA=/Applications/QGIS.app/Contents/Resources/qgis/proj \
    GDAL_DATA=/Applications/QGIS.app/Contents/Resources/qgis/gdal \
    QT_QPA_PLATFORM=offscreen \
      /Applications/QGIS.app/Contents/MacOS/python scripts/00_check_env.py
"""
import os
import sys

from qgis.core import (
    Qgis,
    QgsApplication,
    QgsCoordinateReferenceSystem,
    QgsCoordinateTransform,
    QgsPointXY,
    QgsProject,
)

QGIS_APP = "/Applications/QGIS.app"

# 1. 初期化
QgsApplication.setPrefixPath(f"{QGIS_APP}/Contents/MacOS", True)
qgs = QgsApplication([], False)  # False = 画面(GUI)を使わない
qgs.initQgis()

# 2. 確認
print("Python    :", sys.version.split()[0])
print("QGIS      :", Qgis.version())
print("PROJ_DATA :", os.environ.get("PROJ_DATA"))

crs_6675 = QgsCoordinateReferenceSystem("EPSG:6675")
print("EPSG:6675 :", crs_6675.isValid(), crs_6675.description())

# EPSG:6675 の原点(東経 137°10′、北緯 36°)を WGS 84(EPSG:4326)から変換する
origin_lonlat = QgsPointXY(137 + 10 / 60, 36.0)
transform = QgsCoordinateTransform(
    QgsCoordinateReferenceSystem("EPSG:4326"), crs_6675, QgsProject.instance()
)
print("原点の変換:", origin_lonlat.toString(6), "->", transform.transform(origin_lonlat).toString(3))

# 3. 終了
qgs.exitQgis()

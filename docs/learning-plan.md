# 学習計画と進捗

## 学習フェーズと進捗
- [x] Phase 0: 環境構築(QGIS 起動、`import geopandas` が通る)
- [x] Phase 1: QGIS GUI(市区町村ごとの変電所数と 10km バッファのカバー率を出せる)✅ 11/18 → 正解の値は docs/phase1-results.md、処理手順は docs/processing_history_phase1.md
    ステップ	やること	学べる概念
    ① データ取得	N03(愛知県)と OSM 変電所を data/raw/ に置き、出典を docs/data_sources.md に記録する	データの出典とライセンス
    ② 読込・CRS確認	2つのレイヤの CRS を見る	地理座標系と投影座標系
    ③ 前処理	EPSG:6675 に変換し、面の変電所は点にする	再投影、代表点
        - [x] ③-1 変電所の点を EPSG:6675 に再投影(11/2)→ data/processed/substation_points_6675.gpkg(18 件)
        - [x] ③-2 市区町村を作る(11/3): 再投影 → 所属未定地を除外 → N03_007 で融合 → data/processed/n03_municipalities_6675.gpkg(69 件)
        - [x] ③-3 変電所を「1 か所 = 1 点」にするルールを決める(11/4)
            1. 面を点にする方法: 内部保証点(Point on surface)
            2. 二重カウント: 面の内側にある点は同じ施設とみなし、情報の少ない方を除く → node/1551659855 と way/566534529 を除く
            3. 境界をまたぐ面(9 件): 内部保証点が落ちた市区町村に 1 件として数える
            4. 対象: 鉄道用(substation=traction)と使われていないもの(disused=yes)を除く。種類が NULL のものは残す
        - [x] ③-4 変電所の点レイヤを作る(③-3 のルールを適用)
            A. 変電所の面を EPSG:6675 に再投影(230 件)✅ 11/5
            B. 内部保証点で面を点にする(「パーツ」を含むチェックボックスは外す)(230 件)✅ 11/5
            C. B の結果と ③-1 の点をマージ(248 件)✅ 11/5
            D. 式による抽出で除外 → data/processed/substations_6675.gpkg に保存(228 件)✅ 11/5
               `"id" NOT IN ('node/1551659855', 'way/566534529') AND coalesce("substation", '') <> 'traction' AND coalesce("disused", '') <> 'yes'`
        - [x] ③-5 確認(11/5): 除外 20 件 = id 2 + traction 17 + disused 1(重なりなし)/ `"substation" <> 'traction'` は 100 件、coalesce ありは 231 件(差 131 = substation が NULL の行)
    ④ 件数集計	市区町村ごとに変電所を数える	点が面に含まれるかの判定(point in polygon)
        - [x] ④-1 検算の基準を決める(QGIS 操作なし)
            - 69 市区町村の件数の合計は何件になるべきかを考える(③-4 の 228 件のうち、どの市区町村にも入らない点はあり得るか)
            - 点がちょうど境界線の上にあると、2 つの市区町村で数えられる可能性があることを知っておく
        - [x] ④-2 市区町村ごとに変電所を数える
            A. ツールボックスで「ポリゴン内の点の数をカウント」(英語名 Count points in polygon)を開く(出なければ `count` で検索)
            B. ポリゴン = n03_municipalities_6675、点 = substations_6675、カウントのフィールド名 = NUMPOINTS(初期値のまま)
            C. 出力を data/processed/n03_substation_count_6675.gpkg に保存
        - [x] ④-3 結果を確認する
            A. 出力の地物数が 69 件か(市区町村の行が増減していないか)
            B. 統計パネルで NUMPOINTS の合計が ④-1 の基準と一致するか
            C. NUMPOINTS が 0 の市区町村の件数を数え、地図で位置を見て理由を考える
            D. 境界をまたぐ変電所の面(9 件)のうち 1 件を選び、内部保証点が落ちた市区町村で数えられているかを確かめる
    ★ 寄り道: GeoServer を試す(⑤ の前に実施。準備 約 15 分 + 試し作業 約 30 分)
        目的: QGIS(手元で分析するデスクトップ GIS)と GeoServer(データを Web で配信するサーバー)の役割の違いを知る
        学べる概念: OGC 標準(WMS = 地図を画像で配信、WFS = 地物をデータで配信)、ワークスペース・ストア・レイヤ、サーバー側の再投影
        - [x] G-0 準備(11/12): openjdk 17.0.21 / geoserver-3.0.2-bin.zip を ~/Applications/geoserver に展開 / admin でログイン(サンプルの 5 ワークスペース・28 レイヤ)
            A. Java 17 を入れる(GeoServer は Java 17 か 21 が必要。現在この Mac には Java が入っていない)。`brew install openjdk@17` か Adoptium の Temurin 17 のインストーラ
            B. GeoServer 公式サイトから安定版(3.0 系)の Platform Independent Binary(zip)を取得し、プロジェクトの外(例: ~/Applications/geoserver)に展開する。リポジトリには入れない
            C. `bin/startup.sh` で起動し、ブラウザで http://localhost:8080/geoserver を開き、admin / geoserver(初期パスワード)でログインできることを確かめる
            - Docker を使う方法(`docker run -it -p 8080:8080 docker.osgeo.org/geoserver:3.0.x`)もあるが、Docker Desktop の導入が必要になるため今回は使わない
        - [x] G-1 データを公開する(約 10 分)(11/13: aichi:n03_substation_count_6675、Native / Declared とも EPSG:6675)
            A. ワークスペースを作る(名前: aichi。ワークスペース名は 10 文字以内・空白なしの制約があるため learning_gis は使えない)
            B. ストアを追加する: 種類 = GeoPackage、データベース = data/processed/n03_substation_count_6675.gpkg(絶対パス)、Read only にチェック
            C. レイヤ n03_substation_count_6675 を公開する。宣言された CRS が EPSG:6675 か確認し、境界ボックスを「データから計算」で埋めて保存する
        - [x] G-2 配信された地図とデータを見る(約 10 分)(11/13: 豊橋市 NUMPOINTS 17 / EPSG:4326 の画像は縦に縮む)
            A. Browse Layers(3.0 で Layer Preview から改名。上のメニューの GeoServer の中)の OpenLayers で地図を表示し、市区町村をクリックして NUMPOINTS が見えるか確かめる
            B. WMS の GetMap の URL をブラウザで開き、返ってくるのが「画像(PNG)」であることを確かめる。srs を EPSG:4326 に変えても表示できる理由を考える
            C. WFS の GetFeature(outputFormat=application/json)の URL を開き、返ってくるのが「属性付きの地物データ」であることを確かめる
        - [x] G-3 QGIS から GeoServer に接続して比べる(約 10 分)(11/13: WFS で 69 件・NUMPOINTS 合計 228 が一致 / WMS は属性テーブル不可、地物情報表示は HTML)
            A. QGIS で WMS レイヤと WFS レイヤとして同じレイヤを追加する
            B. WMS レイヤと WFS レイヤで、地物情報表示・属性テーブルで何ができて何ができないかを比べる
            C. WFS レイヤの地物数が 69 件、NUMPOINTS の合計が 228 で、④ の結果と一致するか確かめる
        - 片付け: ターミナルで Ctrl+C(または `bin/shutdown.sh`)で停止する。GeoServer は localhost だけで使い、外部に公開しない(OSM 由来のデータは ODbL のため、公開するならクレジット表記などの条件を確かめる必要がある)
    ⑤ バッファ・カバー率	10km バッファ → 重なりを統合 → 市区町村と交差 → 面積比	バッファ、ディゾルブ、交差
        カバー率の定義: 市区町村ごとに「10 km バッファに含まれる面積 ÷ 市区町村の面積」(0〜1)。面積は EPSG:6675 の平面上で計算する
        - [x] ⑤-1 検算の基準を決める(QGIS 操作なし)(11/17: バッファ 1 つ ≈ 309.0 km²(円 314.16 km² より約 1.6% 小さい)/ 融合後のカバー率は 0〜1 / 交差した面積の合計は 5,169.09 km² 以下)
            - 変電所 1 か所の 10 km バッファの面積は、円なら約何 km² か。QGIS のバッファは円を多角形で近似する(セグメント数 = 4 分の 1 円あたりの辺の数、初期値 5)ため、円より大きくなるか小さくなるかを考える
            - バッファの重なりを統合しないまま市区町村と交差すると、市区町村ごとのカバー率はどうなりうるか(1 を超えることはあるか)
            - 統合したバッファと市区町村を交差した面積の合計は、最大で何 km² になりうるか(③-2 の面積合計 5,169.09 km² との関係)
        - [x] ⑤-2 バッファを作り、重なりを統合する
            A. ツールボックスで「バッファ」(英語名 Buffer、「ベクタジオメトリ」グループ)を開く
            B. 入力レイヤ = substations_6675、距離 = 10000、単位 = メートル、セグメント数 = 5(初期値のまま。Phase 2・3 でも同じ値を使う)、「結果を融合する」(Dissolve result)のチェックは外す
            C. 出力を data/processed/substation_buffer10km_6675.gpkg に保存する(228 件になるか確認)✅ 11/17(228 件、1 つの面積 309,016,994 m² = 正二十角形の理論値と一致)
            D. ツールボックスで「融合」(③-2 と同じツール)を開き、入力レイヤ = substation_buffer10km_6675、基準属性は指定しない
            E. 出力を data/processed/substation_buffer10km_dissolved_6675.gpkg に保存する(1 件になるか確認)
            F. フィールド計算機などで、substation_buffer10km_6675 の面積の合計と substation_buffer10km_dissolved_6675 の面積を比べ、差(重なっていた面積)を記録する
            ✅ 11/17: 融合後 1 件・7,291,783,627 m² / 融合前の合計 70,455,874,717.488 m²/ 差 63,164,091,090.394 m²(11/30 訂正: 以前は丸めた 1 つの面積 × 228 で計算していた)(融合後は融合前の約 10%)/ 融合後は県の面積 5,169.09 km² より大きい(海・県外へのはみ出し)
        - [x] ⑤-3 市区町村と交差し、カバー率を計算する
            A. ツールボックスで「フィールド計算機」(英語名 Field calculator)を開き、入力レイヤ = n03_substation_count_6675、フィールド名 = muni_area_m2、式 = `area($geometry)` で市区町村の面積を追加する(出力は一時レイヤでよい。④ の n03_substation_count_6675.gpkg は上書きしない)
            B. ツールボックスで「交差」(英語名 Intersection、「ベクタオーバーレイ」グループ)を開き、入力レイヤ = A の出力、オーバーレイレイヤ = substation_buffer10km_dissolved_6675 で実行する
            C. B の出力の地物数を確認する。69 件未満なら、バッファと少しも重ならない市区町村が交差の結果から消えている
            ✅ 11/17: A の出力(レイヤ名 muni_area、一時レイヤ)の muni_area_m2 合計 5.16909e+09 m² で ③-2 と一致 / B の出力(レイヤ名 muni_buffer_intersection、一時レイヤ)は 69 件 → E は不要 / 覆われない部分の例: 豊田市南東部・新城市北西部・設楽町南西部の境(三河山間部)
            D. フィールド計算機で B の出力に covered_m2 = `area($geometry)`、cover_ratio = `"covered_m2" / "muni_area_m2"` を追加する
            E. C で 69 件未満だった場合: 「属性で結合(テーブル結合)」(英語名 Join attributes by field value、`結合` で検索)で、A の出力(69 件)に D の結果を N03_007 で結合し、結合できなかった行の cover_ratio を `coalesce("cover_ratio", 0)` で 0 にする
            F. 69 件の結果を data/processed/n03_coverage_6675.gpkg に保存する
            ✅ 11/17: D は 2 回のフィールド計算機(covered_m2 → 一時レイヤ covered、cover_ratio → n03_coverage_6675.gpkg)/ 豊田市(23211)918,142,941.46 m²・838,676,895.60 m²・0.9134(11/30 訂正: 以前は豊橋市と誤記)
            - 面積の式は `$area` ではなく `area($geometry)` を使う。`$area` はプロジェクトの楕円体の設定に従って楕円体面上で計算するため、GeoPandas(平面上の計算)と値がずれる
        - [x] ⑤-4 結果を確認する(11/17)
            A. n03_coverage_6675 の地物数が 69 件で、N03_007 に重複がないか ✅(件数・ユニーク数とも 69)
            B. 統計パネルで cover_ratio の最小・最大が 0〜1 に収まり、covered_m2 の合計が ⑤-1 の上限を超えていないか ✅ 11/17(最小 0.8048・最大 1 / covered_m2 合計 4.98417e+09 m² ≤ 5.16909e+09 m² / 県全体のカバー率 ≈ 0.964)
            C. 県全体のカバー率(covered_m2 の合計 ÷ muni_area_m2 の合計)を計算し、④ で NUMPOINTS が 0 だった 12 市区町村のカバー率を見る(隣の市区町村の変電所でカバーされているか)
            D. 県境に近い市区町村では、隣の県(岐阜・三重・静岡・長野)の変電所がデータに入っていないため、カバー率が実際より低く出ている可能性があることを地図で確かめる
            ✅ C: NUMPOINTS = 0 の 12 件の cover_ratio は 0.8048〜1(隣の市区町村の変電所のバッファでカバーされる)/ 最小は南知多町(0.8048、半島の先端と島)
            ✅ D: 南知多町は陸で他県と接しないため県境の影響は小さい。北設楽郡など他県と接する市区町村は、他県の変電所を含めていないためカバー率が低めに出ている可能性がある(結果の限界)
    ⑥ 保存・記録	GPKG で data/processed/ に保存し、.qgz を保存する	再現性(Phase 2・3 の「正解」になる)
        目的: Phase 2・3 で「同じ入力・同じ設定で、同じ件数と面積になるか」を突き合わせられるように、正解の値と処理の手順を残す
        - [x] ⑥-1 正解の値を docs/phase1-results.md にまとめる(11/18)
            - data/processed/ の出力ごとに、地物数・面積合計(面のレイヤ)・主な値(NUMPOINTS の合計 228、県全体のカバー率 ≈ 0.964 など)を表にする
            - 値はこれまでの学習ログと学習計画に記録済みのものを使い、足りない値だけ QGIS の統計パネルで確かめる
        - [x] ⑥-2 処理の手順を docs/processing_history_phase1.md に残す(11/18。qgis/ は .gitignore の対象のため docs/ に移動)
            A. 「プロセッシング」→「履歴」で、ファイルを出力した処理(再投影・抽出・融合・内部保証点・マージ・カウント・バッファ・フィールド計算機・交差)を確かめる
            B. 各処理の `processing.run(...)` の行(アルゴリズム ID と設定)を、実行順に記録する。パスは絶対パスから相対パスに書き換える
            C. 履歴に残らない操作を補う。一時レイヤを「エクスポート」→「地物の保存」でファイルにした操作(例: polygon_points_6675、merged_6675)は履歴に出ない
            - `processing.run(...)` は Phase 2(PyQGIS)でそのまま使える形なので、Phase 2 の出発点になる
        - [x] ⑥-3 n03_coverage_6675 の列を確かめる(11/18: OSM 由来の 48 列は誤解の原因になるため削除。「フィールドを保持」で 10 列を残し data/processed/n03_coverage_clean_6675.gpkg に保存(69 件、豊田市(23211)の cover_ratio 0.9134 は変わらず。11/30 訂正: 以前は豊橋市と誤記))
            - 交差の結果には、融合したバッファ側の列(id・name・operator など、変電所 1 か所分の OSM の属性)も入っている。融合で基準属性を指定しないと、1 つにまとめた地物の属性はどれか 1 件の値になる
            - この列を残すか消すかを決める(消す場合は、プロセッシングの「フィールドを削除」などで新しいファイルに出し、⑤ の n03_coverage_6675.gpkg は上書きしない)
        - [x] ⑥-4 .qgz を整理して保存する(11/18: 一時レイヤ 5 つを削除、相対パスを確認、開き直して全レイヤ表示 / .qgz 内の一時レイヤ 0 件。GPS の設定に絶対パスが 1 か所残るが、レイヤの読込には使われない)
            A. レイヤパネルの一時レイヤ(muni_area・muni_buffer_intersection・covered など、アイコンに一時レイヤの印があるもの)を削除する。一時レイヤは .qgz を保存しても中身が残らない
            B. 「プロジェクト」→「プロパティ」→「一般」で、パスの保存方法が「相対パス」になっていることを確かめる
            C. qgis/N03_substation.qgz を上書き保存し、QGIS を開き直して全レイヤが表示されるか確かめる
- [x] Phase 2: PyQGIS(GUI と同じ結果をスクリプトで再現)✅ 11/30 → 結果と突き合わせは docs/phase2-results.md
    ゴール: scripts/phase2_pyqgis.py を 1 回実行すると、Phase 1 と同じ処理が最後まで進み、docs/phase1-results.md の値と件数・面積合計が一致する
    方針:
        - 処理は docs/processing_history_phase1.md の `processing.run(...)` を出発点にする(設定値は Phase 1 と同じにする)
        - 出力は data/processed/pyqgis/ に出す。Phase 1 の正解のファイル(data/processed/ 直下)は上書きしない
        - 途中の結果は一時レイヤ(TEMPORARY_OUTPUT)で次の処理に渡し、Phase 1 で【手作業】だったエクスポートもスクリプトに含める
        - スクリプトは ③ → ④ → ⑤ → ⑥-3 の順に少しずつ書き足し、書き足すたびに実行して件数を確かめる
        - 新しい API を使う前に、QGIS 3.44 の PyQGIS の公式ドキュメントで仕様を確かめる
    ステップ	やること	学べる概念
    ① 実行環境	QGIS 同梱の Python でスクリプトを動かし、CRS の変換が正しく動くことを確かめる	QGIS 同梱の Python と .venv の違い、環境変数、黙って失敗する設定
        - 実行コマンド(11/18 に確認): `PROJ_DATA=/Applications/QGIS.app/Contents/Resources/qgis/proj GDAL_DATA=/Applications/QGIS.app/Contents/Resources/qgis/gdal QT_QPA_PLATFORM=offscreen /Applications/QGIS.app/Contents/MacOS/python scripts/<スクリプト名>.py`
        - QGIS 同梱の Python は 3.12.11(.venv とは別物)。`PROJ_DATA` を指定しないと proj.db が見つからず、EPSG:6675 が無効になり、座標が変換されないまま通る(エラーで止まらない)
        - [x] ①-1 scripts/00_check_env.py を作り、QGIS のバージョン(3.44.15)・EPSG:6675 が有効か・EPSG:6675 の原点(東経 137°10′・北緯 36°)が (0, 0) に変換されるかを表示する
        - [x] ①-2 `PROJ_DATA` を外して ①-1 を実行し、何が変わるかを確かめる(設定の誤りが、エラーではなく誤った結果として現れる例)(11/18: EPSG:6675 が False、原点が 137.167,36.000 のまま、エラーなし。件数だけでは気づけないため、CRS と範囲も確かめる)
        - [x] ①-3 .claude/skills/pyqgis-standalone の実行方法(`Contents/MacOS/bin/python3`、`PYTHONPATH`)が今の QGIS と合っていないため、スキルを直すかを決める(11/18: 実行コマンド・PROJ_DATA・雛形を修正)
    ② 最初の 1 処理	③-1(変電所の点の再投影)だけをスクリプトで実行し、18 件・EPSG:6675 を確かめる	スクリプトの初期化と終了、processing.run の入力と戻り値、レイヤの読込(QgsVectorLayer)
        - [x] ②-1 scripts/phase2_pyqgis.py を作る(初期化 → 処理 → 終了の骨組み、パスはプロジェクトのルートからの相対パス)
        - [x] ②-2 再投影を実行し、戻り値の `OUTPUT` が何か(ファイルのパスか、レイヤか)を確かめる(11/18: ファイルに出力 → パスの文字列、TEMPORARY_OUTPUT → QgsVectorLayer。レイヤはそのまま次の INPUT に渡せる。QgsVectorLayer() で包むと TypeError)
        - [x] ②-3 出力のレイヤの isValid()・featureCount()・crs().authid() を表示し、Phase 1 の 18 件・EPSG:6675 と比べる(11/18: True・18 件・EPSG:6675、範囲 x −27,100〜51,225 / y −135,224〜−81,596。レイヤが残ったまま exitQgis() すると segmentation fault になるため、終了前に del する)
    ③ 前処理	市区町村(再投影 → 抽出 → 融合)と変電所の点(再投影 → 内部保証点 → マージ → 抽出)を作る	処理の連結(一時レイヤを次の入力にする)、ファイルへの保存
        - [x] ③-1 市区町村: 69 件、面積合計 5.16909e+09 m² になるか。面積はスクリプトで地物ごとの面積を足して求める(11/20: 69 件。Phase 1 のファイルと同じ 5,169,092,764.698 m²(相対誤差 0)。統計パネルの 5.16909e+09 は 6 桁に丸めた表示のため、突き合わせはファイル同士で行う)
        - [x] ③-2 変電所の点: 途中の件数(230 → 248)と最終の 228 件になるか(11/20: N03 1,033 → 1,031 → 69 / 面 230 → 点 230 → 248 → 228 ですべて一致)
        - [x] ③-3 マージで追加される `layer` 列の値を Phase 1 の merged_6675 と比べる(11/20: 同じ値。マージの入力をファイルにしたため、ファイルのレイヤ名が入る。一時レイヤを渡すと `Reprojected` などアルゴリズムが付けた名前になり、Phase 1 と違う値になる)
    ④ 件数集計	市区町村ごとに変電所を数える	地物の反復(getFeatures)と属性の読み出し
        - [x] ④-1 69 件、NUMPOINTS の合計 228、NUMPOINTS = 0 が 12 件、豊橋市 17 になるか ✅ 11/27(全段階 [OK]。Phase 1 のファイルと直接比較。一時レイヤの段階は書き写した件数と比較。NUMPOINTS は double 型のため 17.0 と表示)
    ⑤ バッファ・カバー率	バッファ → 融合 → 面積の追加 → 交差 → カバー率 → 列を残す	スクリプトでの面積の計算(平面と楕円体)、⑤ の検算の基準の再利用
        - [x] ⑤-1 バッファ 228 件(1 つ 309,016,994 m²)、融合 1 件(7,291,783,627 m²)になるか ✅ 11/30(両方 [OK]。1 つの面積は最小・最大とも 309,016,994 m²、融合後 7,291,783,627 m²。GUI で初期値のままだった SEGMENTS などもスクリプトに書いた)
        - [x] ⑤-2 交差 69 件、covered_m2 の合計 4.98417e+09 m²、cover_ratio が 0.804792〜1、県全体 ≈ 0.964 になるか ✅ 11/30(4 段階とも [OK]。muni_area_m2・covered_m2 の合計も Phase 1 と == で完全一致。cover_ratio の最小・最大、県全体のカバー率も一致)
        - [x] ⑤-3 「フィールドを保持」で 10 列にして data/processed/pyqgis/n03_coverage_clean_6675.gpkg に保存する ✅ 11/30([OK]。fields().names() は GeoPackage の主キー fid を含めて 11 個で、列名は Phase 1 と一致)
        - [x] ⑤-4 フィールド計算機の `area($geometry)` と、PyQGIS の geometry().area() が同じ値になるかを 1 つの市区町村で比べる ✅ 11/30(豊橋市 23201: 保存された値・area($geometry)・geometry().area() とも 261,997,361.389 m²。楕円体 GRS80 は 262,046,510.524 m² で 1.88e-4 大きい(縮尺係数 0.9999² ≈ 0.9998、原点の経線から東へ約 20 km のため 2e-4 より少し小さい))
    ⑥ 突き合わせ	Phase 1 と Phase 2 の最終結果を、件数・面積合計・市区町村ごとの cover_ratio で比べる	突合の目安(件数は完全一致、面積は相対誤差 0.1% 未満)、キー(N03_007)での突き合わせ
        - [x] ⑥-1 scripts/compare_phase1_phase2.py を作り、data/processed/n03_coverage_clean_6675.gpkg と data/processed/pyqgis/n03_coverage_clean_6675.gpkg を比べる ✅ 11/30
        - [x] ⑥-2 件数・面積合計・N03_007 ごとの cover_ratio の差の最大値を表示し、突合の目安を満たすか確かめる ✅ 11/30(件数・面積合計 OK、片方にしかない N03_007 なし、cover_ratio の差の最大 0・差が 0 でない市区町村 0 件。行の順番ではなく N03_007 で対応させる)
        - [x] ⑥-3 結果を docs/phase1-results.md の隣に記録する(Phase 2 の値と差)✅ 11/30 → docs/phase2-results.md
- [x] Phase 3: GeoPandas(1本のノートブックで Phase 1 と同じ結果)✅ 12/10 → 結果と突き合わせは docs/phase3-results.md
    ゴール: notebooks/phase3_geopandas.ipynb を上から順に実行すると、data/raw/ から最終結果まで進み、docs/phase1-results.md の値と件数・面積合計が一致する。最後に Folium の地図でカバー率を見る
    方針:
        - 突き合わせの相手は Phase 1(QGIS)の結果で、Phase 2 の結果には頼らない
        - 1 処理 = 1 セルで書き、各セルの直後に件数(面のときは面積合計)を表示する(スキル qgis-to-geopandas)
        - 読込直後と、距離・面積・重ね合わせの前に CRS を確かめる(スキル crs-check)
        - 出力は data/processed/geopandas/ に出す。Phase 1 の正解のファイルは上書きしない
        - 実行は .venv(Python 3.14.7、geopandas 1.2.0、shapely 2.2.0、pyogrio 0.13.0、pyproj 3.8.0、folium 0.20.0)。QGIS 同梱の Python とは別物
        - 新しい API を使う前に、公式ドキュメント(Context7)で現行の仕様を確かめる
    ステップ	やること	学べる概念
    ① ノートブックの準備	notebooks/phase3_geopandas.ipynb を作り、冒頭のセルに CRS・パス・乱数シードをまとめる	再現性(設定を 1 か所にまとめる)、相対パス
        - [x] ①-1 `source .venv/bin/activate` → VSCode の Jupyter 拡張(または `jupyter lab`)でノートブックを開き、カーネルが .venv の Python か確かめる(12/1: sys.executable は .venv/bin/python。作業ディレクトリは notebooks/ でプロジェクトのルートではない)
        - [x] ①-2 冒頭のセルに定数をまとめる(作業 CRS = EPSG:6675、表示 CRS = EPSG:4326、入力と出力のパス、乱数シード)(12/1: ROOT は CLAUDE.md を目印に上へたどって決める。入力・Phase 1 のパスの exists() はすべて True。OUT_DIR を Phase 1 と分けないと、突き合わせが自分自身との比較になり差が必ず 0 になる)
        - [x] ①-3 パッケージのバージョンを表示するセルを置く(結果が変わったときに、版の違いを疑えるようにする)(12/1: .venv は GEOS 3.14.1・PROJ 9.8.1・GDAL 3.12.4、pandas 3.1.0。QGIS は GEOS・PROJ が同じで GDAL だけ 3.13.3)
    ② 読込・CRS 確認	N03 と OSM の GeoJSON を読み込み、CRS・型・件数を確かめる	読込直後の .crs の確認、1 つの表に点と面が混ざる
        - [x] ②-1 N03 の .shp を読み込み、1,033 件・EPSG:6668・Polygon を確かめる(QGIS の 1,033 件と一致するか)(12/1: 一致。全行が空の N03_002 だけ object 型)
        - [x] ②-2 OSM の GeoJSON を読み込むと、点と面が 1 つの表(248 件 = Polygon 230 + Point 18)になることを確かめ、geom_type で点と面に分ける(QGIS では読込時に 2 つのレイヤに分かれていた)(12/1: 一致。点 + 面の合計 = 248 を assert で確認。面は way 229 + relation 1)
        - [x] ②-3 crs-check の crs_report で、地理座標系か・単位・範囲を確かめる(12/7: 両方 geographic=True・degree。axis は緯度が先、total_bounds は経度が先。OSM の範囲は N03 の 4 辺の内側)
    ③ 前処理	市区町村(再投影 → 所属未定地の除外 → N03_007 で融合)と、変電所の点(再投影 → 面を代表点に → 点と結合 → 除外)を作る	to_crs、dissolve、representative_point、concat、NULL の扱い
        - [x] ③-1 市区町村: 69 件、面積合計 5.16909e+09 m² になるか(12/7: 1,033 → 1,031 → 69、面積合計は Phase 1 と相対誤差 0.0。`dissolve(by="N03_007", as_index=False)` で N03_007 を列に残す。N03_007 の欠損値 0 件)
        - [x] ③-2 変電所の点: 面の代表点 230 件 + 点 18 件 = 248 件 → 除外して 228 件になるか(12/7: 230・18 → 230 → 248 → 228。代表点 230 件とも面の内側、Phase 1 の polygon_points_6675 と id で 230 件対応し距離の最大 0.0、substations_6675 と id の集合が一致)
        - [x] ③-3 除外条件を pandas で書き、QGIS で必要だった coalesce が pandas では要らない理由を、件数で確かめる(`!=` は NaN の行で True になる)(12/7: `!= "traction"` は 231 件 = traction 以外の文字列 100 + 欠損値 131。traction 17)
    ④ 件数集計	市区町村ごとに変電所を数える	空間結合(sjoin)と predicate、groupby、0 件の扱い
        - [x] ④-1 sjoin → groupby で数え、0 件の市区町村が結果から消えることを確かめてから、69 市区町村に戻して 0 で埋める(12/7: predicate="intersects"。groupby の結果は 57 件 = 69 − 12。map で戻すと 12 件が NaN になり float64 にアップキャストされるため、fillna(0) → astype(int))
        - [x] ④-2 NUMPOINTS の合計 228、0 件が 12 件、豊橋市 17 になるか(12/7: 3 つとも一致。Phase 1 の n03_substation_count_6675 と N03_007 で merge → 69 件対応、値の違う市区町村 0。Phase 1 は float64・GeoPandas は int64 だが、比べるときに float64 にそろえられ、整数は誤差なく表せるため != で比べてよい)
    ⑤ バッファ・カバー率	バッファ → 統合 → 市区町村と重ね合わせ → 面積比	buffer の分割数(quad_segs)、union_all / dissolve、overlay
        - [x] ⑤-1 `quad_segs` を指定しない場合と 5 にした場合で、バッファ 1 つの面積を比べる(5 で 309,016,994 m² になるか)(12/9: 初期値は 16(geopandas 1.2.0 の引数は quad_segs=None で中で 16。`resolution` は非推奨の警告)。頂点の数 = 4 × quad_segs で 64 と 20。初期値と 5 の相対誤差 0.01500(約 1.5%、目安 0.1% の 15 倍)なので quad_segs=5 を使う。正二十角形の頂点は正六十四角形の外にはみ出すため、面積が大きくても全体を含むとは限らない)
        - [x] ⑤-2 統合後の面積 7,291,783,627 m²、重ね合わせの結果 69 件になるか。重ね合わせの前に列を絞り、Phase 1 の ⑥-3 で消した 48 列が最初から入らないようにする(12/9: buf5.union_all() は属性のない図形 1 つを返すため、GeoDataFrame(geometry=[...], crs=buf5.crs) で 1 行の表に包む。統合後の面積は Phase 1 のファイルと相対誤差 0.0。muni_count に muni_area_m2 を足して overlay → len・N03_007 の nunique とも 69(全市区町村がバッファと重なり、1 市区町村 = 1 行)。右側が geometry だけなので OSM 由来の列は入らない)
        - [x] ⑤-3 covered_m2 の合計 4.98417e+09 m²、cover_ratio が 0.804792〜1、県全体 ≈ 0.964 になるか。10 列にして data/processed/geopandas/n03_coverage_clean_6675.gpkg に保存する(12/9: covered_m2 の合計は Phase 1 と相対誤差 2.6787696958552708e-15(指数を落とすと 268% と読み違える)。cover_ratio の最小 0.8047917679929357・最大 1.000000000000007(丸め誤差で 1 を超える。0〜1 の判定には許容幅を入れる)、県全体 0.9642250700829227。muni_area_m2 は overlay の前、covered_m2 は後に測る。保存して読み直し 69 件・EPSG:6675・10 列 + geometry で Phase 1 と列名が一致)
    ⑥ 突き合わせ	Phase 1 の最終結果と、件数・面積合計・市区町村ごとの cover_ratio で比べる	突合の目安、キー(N03_007)での結合、差が出たときの確認順
        - [x] ⑥-1 qgis-to-geopandas の compare() で、③〜⑤ の各段階を Phase 1 のファイルと比べる(12/9: 6 段階とも件数一致。面積の rel は最終結果だけ 3.83e-16 で、ほかは 0)
        - [x] ⑥-2 N03_007 で Phase 1 と結合し、cover_ratio の差の最大値を表示する(12/9: 69 件すべて both。差の最大 1.4432899320127035e-14(新城市 23221)、差が 0 でない市区町村 66 件)
        - [x] ⑥-3 差があれば、qgis-to-geopandas の「不一致のときの確認順」で原因を探し、結果を記録する(12/9: muni_area_m2・covered_m2 とも差の最大 4e-6 m² 前後。両側の図形を GeoPandas で測り直すと差 0 → 図形は同じで、面積を計算した道具(QGIS / GeoPandas)の違いによる丸め誤差)→ docs/phase3-results.md
    ⑦ Web 地図	Folium で市区町村ごとのカバー率の地図を作る	表示用の CRS(EPSG:4326)、コロプレス図、出典の表記
        - [x] ⑦-1 最終結果を EPSG:4326 に変換してから Folium に渡す(計算は EPSG:6675、表示は EPSG:4326)(12/10: 4326・69 件、total_bounds は [136.671, 34.574, 137.837, 35.425]。Folium の GeoJson は GeoDataFrame を中で黙って 4326 に変換するが、fit_bounds などに自分で渡す数値は変換しない。fit_bounds は [[南, 西], [北, 東]] で、total_bounds(西・南・東・北)から並べ替える)
        - [x] ⑦-2 cover_ratio で色分けし、ツールチップで市区町村名・NUMPOINTS・cover_ratio を表示する(12/10: branca の LinearColormap(vmin = 最小値 0.8048、vmax = 1)。最も赤いのは南知多町。vmin = 0 では全体が緑になり違いが見えない。vmin = 最小値では違いは見えるが、赤が「ほとんどカバーされていない」と誤解されうる → 伝えたいことで範囲を決め、凡例で範囲を示す)
        - [x] ⑦-3 地図に出典(国土数値情報、© OpenStreetMap contributors)を表記する。地図は手元で見るだけにし、公開する場合は ODbL の条件を確かめる(12/10: GeoJson の attribution で右下に表示、リンクも確認。タイルの出典とは別に、自分で載せたデータの出典を書く)
- [ ] Phase 4: ミニプロジェクト(送電線をテーマに GeoEvolve を使った研究)

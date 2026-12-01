# 03｜三种城市，不是同一块街区模板

边界不是现成行政面。以阶段 2 矢量逐段求道路核密度；用各母本变换的逆变换，把 1990 STF1A 普查地块代表点的三近邻密度带入设计空间。用坡度、道路覆盖、干陆岸线、湖泊和各城市各自的增长约束，从实际路网锚点选取连续地块。16 m 是分析网格，不改变 4 m/px 参照比例。内含道路用地的**总建成区范围**与阶段 0 原版代理口径对应；城市内的次级地块只是从属分层，不能再次加入总面积。

| 城市 | 实测干陆建成区 | SA 区域代理倍数 | 可检查的拓扑、用地和形态 |
|---|---:|---:|---|
| San Fierro | 9.634048 km² | 3.00006× | 旧金山半岛紧凑街网、Market 斜轴，陡坡端头、2 组山坡台地及临海街块；旧城密网不投到湾面。 |
| Las Venturas | 10.477056 km² | 2.90004× | 沿 Strip 平直主轴增长，纵横二阶矩轴比 1.67；26 个度假村超街块与 26 个停车场概念地块从轴向退界生成，再裁进建成区和干地，避开快速路。不是 1992 年真实地契。 |
| Los Santos | 14.363904 km² | 3.40004× | 高速划分盆地网格，GIS 共得 30 个符合筛选大小的网格分区，保留 20 个可读分区面；南侧 **1.175552 km²** 滨海工业带用临海与实际道路可达性选址。工业带接入北侧高密核心。 |

[urban.geojson](<urban.geojson>) 是 EPSG:3310 的 GIS 图层（built_up、urban_parcel、urban_fabric）。[urban.gdml](<urban.gdml>) 是可按 [Geant4 GDML](https://geant4.web.cern.ch/documentation/dev/bfad_html/ForApplicationDevelopers/Detector/Geometry/geomXML.html) 模式读取的对应包，用极薄挤出的面表达计划平面；Z 和材料仅用于容器结构，不是实景高度、建筑量或三维渲染指令。GDML 存投影原点偏移，XY 可恢复原图层米制坐标。组合图只读已落盘的二维土地与路网图层。

独立面积和地块包含关系可用 python stage3_verify.py 回读；重建次序是 python stage3_urban.py，再运行 python stage3_gdml.py urban.geojson urban.gdml --include-plots --require-schema。通过状态见 [stage3-check.json](<stage3-check.json>)。

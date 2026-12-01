# San Andreas · 1992 HD 州域设计交付

可编辑投影矢量、可复算栅格与分层地图，并非只交付一张插画。[分层 SVG](<map.svg>) 可直接打开、放大或在支持 SVG 图层的软件里切换；[PNG 校样](<map-preview.png>) 只作预览。[终检](<stage7.md>) 为 **69/70**，所有硬门槛通过。

| 阶段 | 核心产物 |
|---|---|
| 0 · 尺度冻结 | [scale.md](<scale.md>)、[原版区域数值](<scale-baseline.json>) |
| 1 · 地形水文 | [terrain.geojson](<terrain.geojson>)、[hydro.geojson](<hydro.geojson>)、[DEM](<dem.tif>)、[未填洼 DEM](<dem_raw.tif>)、[D8 汇流栅格](<flow.tif>)、[精确溢流面](<spill.tif>)、[坡面阴影](<hillshade.png>)、[处理说明](<stage1.md>) |
| 2 · 道路 | [roads.geojson](<roads.geojson>)、[阶段说明](<stage2.md>)、[来源核验](<stage2-sources.md>)、[Caltrans 断面控制表](<stage2-caltrans-control.csv>)、[1990 密度原表摘录](<stage2-population.csv>) |
| 3 · 建成区 | [urban.gdml](<urban.gdml>)、[urban.geojson](<urban.geojson>)、[建成区形态](<stage3.md>) |
| 4 · 地标 | [候选](<landmark-candidates.csv>)、[取舍](<landmark-decisions.csv>)、[任务地点](<mission-coverage.csv>)、[landmarks.geojson](<landmarks.geojson>)、[证据口径](<stage4.md>) |
| 5 · 设定 | [naming.md](<naming.md>)、[地名索引](<naming-labels.json>) |
| 6 · 合成 | [map.svg](<map.svg>)、[map-preview.png](<map-preview.png>)、[合成说明](<stage6.md>) |
| 7 · 终检 | [stage7.md](<stage7.md>)、[stage7-check.json](<stage7-check.json>)、[复验脚本](<stage7_verify.py>)、[交付文件指纹](<delivery-sha256.txt>) |

## 在 GIS 中打开

空间参考是 **EPSG:3310（米）**。按要求使用扩展 GeoJSON 容器，带显式 CRS；不是 RFC 7946 的 WGS84 经纬度。若软件无视 CRS 属性而猜作经纬度，请手动指定 EPSG:3310，切勿拿文件当 WGS84 重投影。投影框 [−280000, −130000, −263200, −117200]，全图 4 m / SVG 单位，100% 按 420 × 320 mm 印刷。16 m 的 DEM 分析栅格相当于 4 × 4 参照像素；州图位置为虚构变换，不是现实制图地址。

土地实测 **111.748864 km²**，主岛最远点 **16.416546 km**。区域原版建成面积是公开游戏区域的可复算代理，不冒称 Rockstar 实测。Caltrans 按已授权口径：1992 原资料正文核实通车，原附 **1990** 图仅供编号与分级；两版不互相冒充。1992 非全量 OSM 复刻。地标实际经纬度和设计坐标分别存储；场地和剧情设计不是对历史社会事件的实地复现。

## 快捷复验与重建

1. 可在符合 [依赖列表](<requirements.txt>) 的 Python 环境执行 python stage7_verify.py。它回读既存矢量、栅格、任务表及 SVG，核对 D8、坡度、面积、标注、比例和几何。脚本生成新一次的机器终检摘要。Geant4 模式验证用 python stage3_gdml.py urban.geojson urban.gdml --include-plots --require-schema --verify-only。
2. 要重建全部阶段，从 [尺度冻结](<scale.md>) 起，按各阶段说明和根目录的 stageN 脚本顺序。原始 USGS / Census 大档不重复打包，由程序按留存 URL 获取；两份已查 Caltrans 原文页由控制表链接回报告。最终包包含重建辅助的中间 DEM 拼接栅格；不需重新下载原始 DEM 就能复验或重跑水文。新生成的几何要过各自阶段 gate 后才允许调用合成程序。
3. GeoJSON 的道路分级、车道分配、节点设计标高、累计桩距和概念工程段在属性中。GDML 的 1 m 挤出仅用于保存精确平面孔洞/轮廓；任选同源 GeoJSON 做 GIS 分析。不宣称完成 Geant4 物理运行或 GTA 游戏内导入。

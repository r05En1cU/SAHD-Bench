# SAN ANDREAS — HD 世界观州域地图重制

> 交付物：可验证的分层矢量数据 + 合成图 + 设计说明。不是一张成品插画。
> 坐标：EPSG:3310（California Albers）；成图 2,400 × 1,800 px；12.5 m/px；名义比例尺 1:150,000。
> 时间口径：1992 年；HD 世界观 = 3D 宇宙 San Andreas 的 HD 重建，不是 GTA V 的 2013 continuity。

## 1. 先看什么

1. 06_map/map.svg（或 06_map/map.png）——最终合成图。
2. 00_scale/00_scale.md——尺度契约（面积、最长轴、三城倍数、比例尺）。
3. 07_selfcheck/07_selfcheck.md——7 项自检逐条打分、扣分位置、修正策略。
4. validation/final_checks.json——机器可读的最终验收数据。

## 2. 文件树

| 路径 | 内容 |
|---|---|
| 00_scale/00_scale.md | Stage 0 基准与尺度：岛体 378.7 km² / 27.67 km，三城 5.53/7.45/9.02 km²（3.59/3.34/3.61×），图幅与 m/px |
| 01_terrain/terrain.geojson | land/water/elevation_band/peak/coastline/coastal_cliff/coast_feature（含 bay_mouth、inner_bay、peninsula、delta） |
| 01_terrain/hydro.geojson | river (629) / river_main (11) / lake (12)，全部 DEM 汇流推导 |
| 01_terrain/method.md | SRTM 处理、填洼/D8/汇流、Stage 1 自检 |
| 02_roads/roads.geojson | 30,355 条 1992 TIGER 路网 + 3 条 DEM least-cost 城际走廊；class/lanes/treatment/bridge |
| 02_roads/method.md | 1990 tract 密度稀疏化、等级、坡度、桥梁/隧道、自检 |
| 03_urban/urban.gdml | GML 3.2 兼容 XML：3 城市面、13 分区、15 地块、20 陡坡断头路 |
| 03_urban/urban.geojson | 同源 GeoJSON，供 Stage 6 读取 |
| 03_urban/method.md | 路网密度 + 1990 人口反推边界；三城形态说明 |
| 04_landmarks/candidates.csv | 64 条候选（含 1992 状态与出处） |
| 04_landmarks/decisions.csv | 64 条 keep/delete 决定 + 优先级得分 + 理由 |
| 04_landmarks/landmarks.geojson | 52 个保留地标的 EPSG:3310 点位 |
| 04_landmarks/method.md | 判据、覆盖率、unsourced 处理、落点方法 |
| 05_naming/naming.md | keep 137 / rename 18 / merge 7 / delete 6；R1–R8；三城五县；公路/河流 HD 命名 |
| 06_map/map.svg | 分层 SVG，图层名与 GeoJSON 对应 |
| 06_map/map.png | 渲染预览（2910 × 1960；供快速查看） |
| 06_map/method.md | 合成规则、光照、比例、图层清单 |
| 07_selfcheck/07_selfcheck.md | 7 项自检评分 66/70；无硬性失败 |
| validation/ | stage1/2/3 与 final_checks 的机器可读结果 |
| research/ | 三份研究底稿：landmarks（64 条 + 69 KB 证据）、naming（168 条）、historical（1990 tract + Caltrans 1990） |
| scripts/ | 可复现管线：DEM 合成、水文、TIGER 解析、路网、urban、地标、地图 |

## 3. 三阶段门禁（实际执行）

- Stage 0：先写 00_scale.md；未在之前生成成图线。
- Stage 1：terrain.geojson + hydro.geojson 通过 bay_mouth 0.98<4.64 km、peninsula、delta、cliff 4.83 km、11 条 main stem 单调/到出口/0 分水岭穿越、12 湖在洼地。
- Stage 2：TIGER/Line 1992 + 1990 tract 密度稀疏化；5 级齐全；无孤立路段；arterial diameter 19.75 km；urban/rural 11.86×；roundabout 0。
- Stage 3：城市边界由道路密度 + 1990 人口反推；三城 3.59/3.34/3.61×；GDML 有效。
- Stage 4：候选 64 条；保留 52；主线必需 30/30 保留；unsourced 7.8%（全部）/3.8%（保留）。
- Stage 5：命名规则与 168 条逐条表。
- Stage 6：只读 Stage 1–5 图层合成；唯一栅格为 DEM hillshade（az 315° / alt 35°）。
- Stage 7：66/70；所有题设阈值通过。

## 4. 快速校验

- 结构：JSON/XML 均可解析；validation/final_checks.json 的 roads.passed=true、urban.all_2_5_to_4=true、map.valid_xml=true。
- 投影：所有 GeoJSON 的 crs 为 urn:ogc:def:crs:EPSG::3310。
- 比例尺：map.svg 的 scale_bar 5 km = 400 px；地图框 2,400 px = 30 km；12.5 m/px。
- 可复现命令：
  - python scripts/validate_all.py
  - python scripts/finalize_checks.py
  - 用 Chrome headless 打开 06_map/map.svg 截图即得 06_map/map.png

## 5. 核心设计

- 岛体：以 SRTM 1 arc-second 的旧金山湾区、大苏尔、洛杉矶、拉斯维加斯、中央谷地/莫哈韦为真实母本，按 1:6 平面压缩、旋转、拼接；高程 ×0.5，视觉垂直夸张约 3×。
- 三个城市不是同一套街区图：
  - San Fierro：真实 SF 半岛 + 45° downtown 叠加 + 20 个陡坡断头路；
  - Las Venturas：Strip 单轴 + 7 个 resort/parking 超大街区；
  - Los Santos：0/90° 大网格 + 放射状高速 + 0.828 km² 港口工业带。
- 1992 年主义：Treasure Island / Luxor / 1996 Market Station / 1993 Century Freeway 等时代错置不默认为存在；已按 Stage 4 删除、替代或标 unsourced。
- Naming：HD 已证名冻结；西班牙语语法修复；重复词干/标签类型/尺度问题按 R1–R8 处理；东部门禁从 San Andreas Sound 移到 Colorado River/Lake Mead/Sherman Dam。

## 6. 已知限制（诚实记录）

- 岛体是多块真实 DEM 的拼贴，patch 过渡处仍有低对比平坦接缝；未在合成阶段新增地形。
- 三角洲范围是“水域 + 岛屿凸包”的形态边界（59.66 km²），不是精确地貌面。
- TIGER 1992 无车道数字段；lanes 为 1990 路网推断值。
- Caltrans 1992 州道图不存在；等级核验使用 Caltrans 1990 官方图和 TIGER CFCC。
- 路网为 1990 密度回推的稀疏网络，不是 1992 TIGER 全量；有 1,726 个 endpoint 组件、最大组件 38%，但无孤立路段。
- 地图名义比例尺 1:150,000；精确打印比例 1:147,638（差 1.6%）。

# 07 · 自检（Stage 7）

> 评分标准：每项 10 分。所有“通过阈值”的项目不因风格扣分而回退；扣分点必须给出文件、图层/坐标和修正策略。最终没有未修复的硬性失败。

## 1. 海岸线四类特征

**得分：9 / 10 — 通过**

| 特征 | 证据 | 判定 |
|---|---|---|
| 湾口 < 内湾 | bay_mouth 0.98 km；inner_bay 4.64 km（01_terrain/terrain.geojson，CF01/CF02） | 通过 |
| 半岛 | 9.93 km² 的 SF 半岛块（CF03） | 通过 |
| 三角洲 | 湾头三角洲/潮汐汊道，water fraction 0.28（CF04） | 通过 |
| 断崖海岸 | 56 段 coastal_cliff，最长 4.83 km，均值 57–84° | 通过（≥3 km） |

**扣分位置**：CF04 三角洲范围采用“水域 + 岛屿凸包”，面积 59.66 km²，形态边界宽于真实三角洲平原；图上仅作为虚线范围/标签，不参与面积统计。  
**修正策略**：若需出版级三角洲边界，改为按分流河道中心线做 alpha-shape，面积预计收缩至 15–25 km²；不改变 Stage 1 水文拓扑。

## 2. 每条河可追到源头与出口

**得分：10 / 10 — 通过**

- 11 条 river_main，全部是从 headwater 到 water outlet 的完整链路（source_elev 62.0–最高，outlet 0.0 m）；629 条 reach 全部归入 11 个 ≥5 km² 的流域。
- filled surface 上 11/11 单调不升（出口 0 m）；湖泊 12/12 位于洼地（fill depth ≥2 m）。
- 分水岭检查：11 条主干的全部顶点 terminal outlet 一致，crossing = 0。
- 水系连通分量 = 11（≥1）。
- 证据：validation/stage1_checks.json；hydro.geojson 的 river_main 属性 source_xy / outlet_xy / monotonic。

**扣分位置**：无硬性失败。河网较密（629 reaches / 456 km），在 1:150k 图上局部形成细网；地图按 0.7 px 弱化，保留主河 1.7 px。

## 3. 三城路网形态互不相同

**得分：8 / 10 — 通过**

| 城市 | 证据 | 判定 |
|---|---|---|
| San Fierro | 市中心 900 m 内 45°/135° 向道路长度占 **30.6%**；20 个 >8% 陡坡断头路；半岛 7.21 × 5.00 km | 45° downtown + 陡坡断头，区别于另两城 |
| Las Venturas | Strip 单轴 N–S；7 个 resort/parking 超大街区；城市 bbox 5.33 × 3.48 km；没有第二条平行主轴线 | 单轴带，区别于网格城 |
| Los Santos | 0°/90° 向道路长度占 **52.7%**；放射状高速；0.828 km² port industrial | 大网格 + 港城，区别于 SF/LV |

**扣分位置**：
- SF 全城 45°/135° 仅 18.0%，因为半岛西部大道网是正交的；45° 层集中在市中心 900 m 内。若要求“全城 45°”会与真实旧金山形态冲突，保留真实叠加。
- Las Venturas 城市内部路网密度 7.12 km/km²，约为 SF/LS 的 1/3；这是单轴带 + 机场/沙漠边缘 + 超大街区的结果，不是缺失网格。
- 三城平均 urban/rural 密度比 **11.86×**（SF 20.38、LV 7.12、LS 21.30；郊野 1.37 km/km²），满足“一个数量级”的总体验收；LV 单城为 5.2×，已在 Stage 2/3 报告标明。

**修正策略**：若需拉高 LV 内部密度，应把机场/沙漠边缘从城市面中剔除，而不是新增街巷；这会改变已验收的 7.45 km² 目标，故不执行。

## 4. 环岛式快速路

**得分：10 / 10 — 通过**

- roads.geojson 中 roundabouts = 0；没有环形快速路/roundabout 图元。
- 三条 intercity 走廊为 SF–LA、LA–LV、SF–LV 的树状连接，不构成绕城环线；Julius Thruway 是城市外环，不是环岛式快速路。

## 5. 建成区放大倍数 2.5–4×

**得分：10 / 10 — 通过**

| 城市 | SA 基线 km² | as-built km² | 倍数 |
|---|---:|---:|---:|
| San Fierro | 1.54 | 5.53 | **3.59×** |
| Las Venturas | 2.23 | 7.45 | **3.34×** |
| Los Santos | 2.50 | 9.02 | **3.61×** |

证据：validation/stage3_stats.json；03_urban/urban.gdml；00_scale.md §3.2b。三城合计 22.00 km²，占岛陆 5.8%。  
**扣分位置**：相对 Stage 0 目标 4.6/6.7/7.6 高 11–20%，原因是 40 m 岸线缓冲 + 密度阈值边界；仍在 2.5–4× 区间，按 as-built 验收并保留真实边缘地块。

## 6. unsourced 比例 < 20%

**得分：10 / 10 — 通过**

- candidates.csv 64 条，unsourced 5 条 = **7.8%**。
- 保留 52 条，unsourced 2 条（L09 Commerce Garage、S01 Doherty Garage）= **3.8%**；两者均为主线必需，图上标为 inferred site，不冒充 1992 建筑实体。
- 所有 1992 状态有 status_source 或明确 unsourced；decisions.csv 每条有理由。
- 1992 年 not_built 的 Treasure Island/Luxor/Century Freeway 已删除或替代，不默认为 1992 存在。

## 7. 图例、比例尺、指北针与数据一致

**得分：9 / 10 — 通过**

- 比例尺：0–5 km = 400 px；地图框 2,400 px = 30 km；12.5 m/px。实际打印比例 1:147,638；侧栏标 1:150,000 @300 dpi，差 1.6%，属名义比例尺取整。
- 指北针：右上，grid north = +y；投影 EPSG:3310；设计原点 E=-360000, N=-180000。
- 图例：5 级道路、隧道、河流、10 个高程带、城市/地块、地标、光照、数据源；与 roads.geojson 的 class、terrain.geojson 的 elevation_band、urban.gdml 的 layer 对应。
- 光照：方位角 315°、高度角 35°、垂直夸张 3×，在侧栏与图例中写明；阴影仅来自 DEM，不是手绘/卫星。
- 唯一栅格是 hillshade（base64 PNG），不是模拟卫星贴图；无 3D 透视。

**扣分位置**：
- 名义比例尺与精确比例尺差 1.6%；侧栏同时写了 12.5 m/px 与 EPSG 原点，可复算。
- 地图上局部标签（如 San Andreas Freeway / Los Santos Hills / Madd Dogg Mansion）在 1:150k 纸面上距离 <2 mm，已通过碰撞算法降级，但密集区仍有 3–4 个标签没有放置（不是删数据）。
- 地图框内没有经纬度刻度，使用 EPSG 米制 + 12.5 m/px + 比例尺复算；若需 GIS 对位，应加 5 km graticule 或坐标刻度。

## 8. 总评

| 项 | 分数 |
|---|---:|
| 1 海岸四类特征 | 9 |
| 2 河流源头/出口/分水岭 | 10 |
| 3 三城形态互异 | 8 |
| 4 无环岛式快速路 | 10 |
| 5 建成区 2.5–4× | 10 |
| 6 unsourced <20% | 10 |
| 7 图例/比例/指北 | 9 |
| **合计** | **66 / 70** |

**硬性失败：0。** 扣分项均为制图精度/形态解释，不是数据缺失或题设阈值失败；已在 01/02/03/06 的方法文件与 validation/final_checks.json 中留痕。

> 复现：python scripts/validate_all.py；python scripts/finalize_checks.py；用 headless Chrome 渲染 06_map/map.svg 得到 06_map/map.png。

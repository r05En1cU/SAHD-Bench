# 01 · 地形与水文（Stage 1）

## 1. 真实 DEM 来源与处理链

| 项目 | 内容 |
|---|---|
| DEM | NASA/USGS SRTM 1 arc-second（约 30 m），AWS Terrain Tiles / Skadi 公开镜像，HGT gzip 瓦片 |
| 真实母本 | 旧金山湾区 + 三角洲、大苏尔/圣卢西亚岭海岸、洛杉矶盆地、拉斯维加斯谷地、中央谷地/内华达沙漠 |
| 投影 | EPSG:3310（California Albers），先投影，再按 1:6 平面压缩置入岛体 |
| 垂直 | ×0.5 设计高程（相对 1:6 平面，视觉垂直夸张约 3×） |
| 成图网格 | 2,400 × 1,800，12.5 m/px；岛体 30 × 22.5 km 图幅内 |

处理步骤（scripts/compose3.py → compose5.py → smooth_coast.py → finalize_coast2.py）：

1. 读取 SRTM 瓦片，双线性采样；
2. 用统一 patch affine（平移、旋转、1:6 缩放）把湾区/大苏尔/洛杉矶/拉斯维加斯/中央谷地/莫哈韦拼接到设计平面；
3. 以真实 DEM 的 0 m 等值线（海/湾/三角洲水面）作为水域源，叠加平滑的岛形包络，形成最终海岸；
4. 海岸线做 Chaikin 平滑 + 30 m 简化 + 35 m buffer 回栅格，消除 SRTM 阶梯；
5. 高程分带、峰值、陡崖、海崖由最终 DEM 直接提取，禁止手绘等高线。

## 2. 海岸四类特征（可复算）

| 特征 | 数据证据 | 结果 |
|---|---|---|
| **湾口窄于内湾** | 湾口横断面 y=15.0 km：水宽 **0.98 km**；内湾 y=17.0 km：水宽 **4.64 km** | 通过（0.98 < 4.64） |
| **半岛** | SF 半岛 land block：面积 9.93 km²；海—陆—湾三明治结构 | 通过（CF03） |
| **三角洲** | 湾头三角洲/潮汐汊道区，water fraction 0.28，水域+岛屿凸包 59.66 km² | 通过（CF04） |
| **断崖海岸** | 大苏尔型海岸，陡崖段 56 段，最长 **4.83 km**，平均坡度 57–84° | 通过（≥3 km） |

其他地形输出：8 个峰值（最高 899.8 m 设计高程）、710 个高程带多边形、31 段海岸线。

## 3. 水文方法（DEM 驱动，不画河）

1. **优先淹没填洼**（priority-flood）：以海/湾/三角洲水面为种子，向内陆生长，记录 filled elevation 与 parent 指针；得到无闭合洼地的水文曲面。
2. **D8 流向**：在 filled 曲面上取最陡下降邻居；平坦单元回落到 priority-flood parent，避免闭环。
3. **汇流累积**：Kahn 拓扑累积，land cell 初始 1。
4. **河网提取**：acc ≥ 1000 且属于面积 ≥5 km² 的 11 个出口流域；共 629 个 reach，456.2 km。
5. **主干**：每个流域从最长 source-to-outlet 路径提取 11 条 river_main。
6. **湖泊**：filled − z > 2 m 且面积 ≥0.05 km² 的洼地，保留 12 个，总面积 6.068 km²，最大深 43.8 m。
7. **流域**：每个 land cell 追到 terminal outlet，用于“河流是否穿分水岭”检查。

## 4. Stage 1 自检（validation/stage1_checks.json）

| 检查项 | 值 | 判定 |
|---|---|---|
| 每条河可追到源头与出口 | 11/11 条主干的 source 为无上游的 headwater；mouth 为 water outlet；全部 reaches 归入 11 个流域 | 通过 |
| 河流海拔单调下降 | 11/11 main stems 在 filled surface 上单调不升；水体出口 0.0 m | 通过 |
| 无河流跨越分水岭 | 11 条主干的顶点均落在同一 terminal basin；crossing=0 | 通过 |
| 水系连通分量 | 11 个流域 / 至少 1 | 通过 |
| 湖泊位于洼地 | 12/12，fill depth ≥2 m | 通过 |
| 陆地面积 | 378.72 km² | 与 Stage 0 契约偏差 -3.4% |

## 5. 输出

- 01_terrain/terrain.geojson：land / water / elevation_band / peak / coastline / coastal_cliff / coast_feature（bay_mouth, inner_bay, peninsula, delta）
- 01_terrain/hydro.geojson：river (629) / river_main (11) / lake (12)
- validation/stage1_checks.json、validation/stage1_stats.json
- 所有几何为 EPSG:3310 米制；属性含 length_m/area_km2/elev_m。

## 6. 已知限制

- 岛体是多个真实 DEM patch 的拼贴，patch 过渡处仍有低对比的平坦接缝；已在 hillshade/高程带中降低对比，未在合成阶段新增地形。
- 三角洲的 59.66 km² 是“水域 + 岛屿凸包”的形态范围，不是单一三角洲平原；图上仅作虚线范围/标签，不当作精确地貌面。
- SRTM 城市平坦区会把 0 m 低地误判为水面；本图用真实海岸 patch + 平滑包络抑制，洛杉矶港池/旧金山盐田仍保留矩形感（真实地物）。

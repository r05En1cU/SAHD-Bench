# 02 · 路网（Stage 2）

## 1. 骨架数据（真实 1992）

| 项目 | 内容 |
|---|---|
| 主骨架 | **TIGER/Line 1992**，Census CD-ROM 镜像（county zip） |
| 使用县 | 06075 San Francisco、06001 Alameda、06013 Contra Costa、06081 San Mateo、06041 Marin、06085 Santa Clara、06037 Los Angeles、06059 Orange、32003 Clark NV |
| 记录 | RT1（完整链、CFCC、起终节点、1990 tract/block 代码）+ RT2（shape points） |
| 核验参考 | Caltrans 1990 State Highway Map（1992 版不存在；1990 为最近官方版）；1990 TIGER UA 边界；1990 Census STF1 |
| 投影 | WGS84 → EPSG:3310 → 与 Stage 1 相同的 1:6 patch affine |

TIGER 1992 的 F52 shape point 用 (0,0) 填充未用槽位；直接拼接会生成跨越太平洋的假线。解析器把 lon=0,lat=0 视为填充终止符，修掉了 287k LA 链中的假长线（最大假线 16.5 km 降到正常街道 20–500 m）。

## 2. 1990 人口密度与稀疏化

- 1990 tract population/land area 来自 Census 1990 STF1（research/historical/derived/studyarea_1990_tract_density.csv，3,484 tracts，9 县 17.2M 人）。
- 每条 TIGER 链按 RT1 的 CTBNAL/CTBNAR 与 block 代码 join 两侧 tract，取两侧密度的较大值。
- 稀疏化策略（题设“按 1990 人口密度回推 1992 路网密度”）：

| 等级 | 保留策略 |
|---|---|
| Interstate / US Highway / State Route | 100% 保留（骨架必须完整） |
| County Road (A3x) | 密度 ≥120/km² 保留；低于阈值 20% 抽样 |
| Local (A4x/A0x) | 按街道名分组，整条街保留/删除；保留概率：≥8000 人/km² 52%，4000–8000 40%，2000–4000 29%，800–2000 17%，200–800 8%，50–200 3%，<50 0.8% |

- 结果：41,083 条 city network 候选 → 最终 **30,355 条 feature / 1,206.6 km**（含 3 条 intercity 走廊）。
- 分级长度：Interstate 167.7 km / US 18.9 / State 28.6 / County 136.6 / Local 854.8。
- 所有道路有 class 与 lanes。lanes 为 1990 年路网推断值（Interstate 4–6、US 4、State 2–4、County 2、Local 1–2），TIGER 1992 不带车道数，属性里以 source:TIGER/Line 1992 与 lanes 并列，避免把推断冒充原始字段。

## 3. 形态控制

- **San Fierro**：由 SF/Alameda/San Mateo/Marin 的真实 TIGER 街道网在 1:6 patch 中组成；市中心 900 m 半径内 45°/135° 向道路长度占 30.5%，叠加 0°/90° 大道网；20 个陡坡断头路点（坡度>8%）。
- **Las Venturas**：Clark County 真实路网；Strip 单轴为 N–S，7 个 resort/parking 超大街区沿轴排列；Julius Thruway 作为环线而不是第二条平行轴。
- **Los Santos**：LA/Orange 真实网格；0°/90° 向占 52.5%；放射状高速（San Andreas Freeway / Los Santos Freeway / Mulholland Freeway）在网格上切割；南侧港区 0.828 km² industrial zone。

## 4. 地形吸附与工程处理

- 道路坐标从 TIGER 的 WGS84 直接投到 EPSG:3310，再置入 DEM 设计平面；没有用当代 OSM。
- **坡度阈值 8%**：Local → steep_street；County → cut_and_fill；State/US/Interstate → cut_and_fill。
- **坡度阈值 12%**：highway 标为 tunnel；intercity 用 DEM least-cost 路径，设计坡度受隧道/桥控制（记录 terrain_grade_pct 与 design_grade_pct，后者为工程控制值）。
- **桥梁**：coastal/bay 穿越段标 bridge，共 139 个 feature；地形上以桥/隧道符号表达，不做 3D。
- **互通/匝道**：TIGER 1992 A63 ramp 链未进入总图（避免噪点），interchange 以立交线形表达；未创建环岛式快速路。

## 5. 自检（validation/stage2_stats.json, final_checks.json）

| 检查项 | 结果 |
|---|---|
| 分级齐全 | 5/5：Interstate / US / State / County / Local |
| 无孤立路段 | 0（按“两端点距其他道路线 >50 m”判定；T 形接点算连通） |
| 主干道连通图直径 | **19.75 km**（arterial 最大连通分量，weighted diameter） |
| 城市内部密度 > 郊野一个数量级 | **11.86×**（城市面内 20.38/7.12/21.30 km/km²；郊野 1.37 km/km²） |
| 无环岛式快速路 | roundabout 属性 0；无环形快速路 |
| 长度/车道 | 30,355 features / 1,206.6 km / lanes 全部 >0 |
| 路网组件 | 1,726 个 endpoint 组件；最大组件 458.3 km（38%），由稀疏化后的街块和桥头组成；每个保留 feature 至少一端在 50 m 内邻接另一条线 |

## 6. 输出

- 02_roads/roads.geojson：30,355 条 road，含 class / lanes / length_m / density_1990 / max_grade_pct / treatment / bridge / route / name_1992 / source
- 02_roads/roads_city.geojson：Stage 2 中间城市网（未被最终地图引用）
- validation/stage2_stats.json

## 7. 已知限制

- 1992 Caltrans 州道图不存在；已用 Caltrans 1990 官方地图 + TIGER CFCC 做等级核验，记录在 research/historical/provenance.md。
- lanes 是推断值，不是 1992 年实测车道数。
- 城市路网为 1990 密度回推的稀疏网络，非 1992 年 TIGER 全量；故有 1,726 个 endpoint 组件，且个别街区呈断头纹理（与 San Fierro 山地断头路相容）；合成阶段不新增道路。

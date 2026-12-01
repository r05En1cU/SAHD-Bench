# 06 · 绘制（Stage 6）

## 1. 合成原则

- 只读取 **Stage 1–4 已落盘的 GeoJSON**：terrain.geojson、hydro.geojson、roads.geojson、urban.geojson、landmarks.geojson；不新增任何地物、不手绘等高线、不在合成阶段改城市边界。
- 输出 map.svg 的分层名与 GeoJSON 的 layer/class 属性一一对应：
  - terrain_land / terrain_elevation_bands / terrain_relief / terrain_coastline / terrain_coastal_cliff
  - hydro_water / hydro_lakes / hydro_rivers / hydro_rivers_main
  - urban_area / urban_districts / urban_parcels / steep_dead_ends
  - roads_local / roads_county / roads_state / roads_us / roads_interstate / roads_structures
  - landmarks / labels / map_furniture（scale_bar, north_arrow, sidebar）
- 地图坐标系：EPSG:3310 米制 → 屏幕像素按 12.5 m/px，y 轴翻转。地图框 2,400 × 1,800 px；右侧 430 px 设计说明栏；总幅 2,910 × 1,960 px。

## 2. 地形

- 高程带：来自 terrain.geojson 的 710 个 elevation_band 多边形，10 个真实高程带（0–30, 30–80, 80–150, 150–250, 250–400, 400–600, 600–850, 850–1150, 1150–1500, 1500+ m），无装饰性色块。
- 山体阴影：**唯一栅格图层**，由 DEM 以方位角 315°、高度角 35°、垂直夸张 3× 计算；只在陆地 alpha 非零，水域透明。不是卫星贴图、无 3D 透视。
- 海岸线：terrain.geojson 的 coastline 31 条 + coastal_cliff 56 段；断崖用棕色短虚线表示，不画岩壁 3D。
- 光照/高程/垂直夸张在图例中明确写出。

## 3. 水系

- 主河 11 条（river_main）以深蓝 1.7 px；629 条 reach 以 0.7 px 淡蓝；12 个湖泊填色。
- 河网来自 Stage 1 的 DEM 汇流；合成阶段没有新增任何河道。

## 4. 路网

- 按 class 分色/分宽：Local 0.62 px、County 1.0 px、State 2.0 px、US 2.7 px、Interstate 3.4 px；高速有浅色 casing。
- 桥梁/隧道在 roads_structures 中：隧道深色虚线，桥浅色点线；不改变真实线形。
- 局部道路保留 1990 密度稀疏化后的街区肌理；城市内可见街块，郊野稀疏。

## 5. 建成区与地标

- 城市面 3 个、分区 13、地块 15（Vegas resort/parking 7、LS port industrial 1、其余 block）、陡坡断头路 20 个点。
- 52 个 Stage 4 地标点：主线必需点红色星形，其他点米色圆点；约 27 个关键标签；没有在合成阶段新增地标。

## 6. 图面要素与比例

| 要素 | 规格 |
|---|---|
| 北箭头 | 地图框右上，grid north = +y |
| 比例尺 | 0–5 km，400 px；1 km = 80 px；12.5 m/px |
| 比例尺文字 | 1:150,000 @300 dpi（精确 1:147,638，差 1.6%） |
| 指北/投影 | EPSG:3310，设计原点 E=-360000, N=-180000 |
| 图例 | 5 级道路、隧道、河流、10 个高程带、城市/地块、地标、光照与数据源 |
| 侧栏 | 面积、最长轴、建成区合计、比例尺、数据源、阶段验证说明 |

## 7. 与数据的一致性检查

- validation/final_checks.json 的 map 节：XML 有效，layer_ids 覆盖 terrain/hydro/roads/urban/landmarks；比例尺 5 km=400 px；frame=2,400 px=30 km；azimuth 315°/altitude 35° 文本存在；仅 1 张 base64 栅格（hillshade），无卫星贴图。
- 没有在合成阶段新增 geometry：地图生成器只遍历前述 GeoJSON；标签文字/图例/图框是 cartographic furniture。

## 8. 输出

- 06_map/map.svg（约 4.3 MB，分层 SVG）
- 06_map/map.png（headless Chrome 渲染，2910×1960，供预览）
- 06_map/method.md（本文件）

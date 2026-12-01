# 03 · 建成区（Stage 3）

## 1. 方法：路网密度 + 1990 人口

- 输入：Stage 2 的 1,208 km 道路（每条带 density_1990）、1990 tract 密度点、Stage 1 陆地/ DEM。
- 在 25 m 栅格上对道路长度采样，采样权重 = 1 + 1.5 × min(density_1990/8000, 1.5)，再作 σ=175 m 高斯核；叠加 1990 人口密度高的 tracts。
- 对每个城市锚点取 6 km 范围，扫描密度分位阈值（50–99.7%），保留离锚点 <6 km 的连通分量，选与目标面积最接近的一组。
- 最后用 40 m 岸线缓冲 + 18 m 简化成多边形；边界来自密度场，不是手绘。
- 输出 GDML（GML 3.2 兼容 XML）+ urban.geojson。

## 2. 三城 as-built

| 城市 | 面积 km² | SA 基线 | 放大倍数 | 边界 bbox km | 形态证据 |
|---|---:|---:|---:|---|---|
| San Fierro | **5.53** | 1.54 | **3.59×** | 7.21 × 5.00 | 半岛密网；市中心 900 m 内 45°/135° 向 30.5%；20 个 >8% 陡坡断头路 |
| Las Venturas | **7.45** | 2.23 | **3.34×** | 5.33 × 3.48 | Strip 单轴 N–S；7 个 resort/parking 超大街区；没有第二条平行主轴线 |
| Los Santos | **9.02** | 2.50 | **3.61×** | 6.50 × 8.35 | 0°/90° 向 52.5%；放射状高速切割；南侧 0.828 km² 港口工业带 |

**均在 2.5–4× 题设区间**。相对 Stage 0 目标的 +11% 至 +20% 偏差已记录在 00_scale.md §3.2b；按 as-built 验收。

## 3. 三套互不相同的街区图

- **San Fierro**：真实 TIGER SF 半岛 + East Bay 网络；市中心 45° 叠加在正交大道上；陡坡端点保留为断头路（不是网格噪声）。分区：Peninsula / North Shore / East Bay / South Bay / Marin（实际多边形 4 个，Marin 与 North Shore 有合并）。
- **Las Venturas**：真实 Clark County 网格稀疏化后，沿 Strip 单轴布置 7 个 resort/parking parcel；Downtown / The Strip / Henderson / Airport 分区。没有复制 SF 的 45° 网格。
- **Los Santos**：真实 LA/Orange 网格；Central / Westside / South Bay–Port / Eastside / Vinewood Hills 分区；港区用独立 port_industrial_zone 面，高速切割由 Stage 2 的三条 intercity + TIGER 放射线表达。

## 4. GDML 结构

根元素 gml:FeatureCollection（EPSG:3310），每个 feature 带：

- gml:name
- urban:layer（urban_area / urban_district / urban_parcel / steep_dead_end）
- urban:city、urban:area_km2、urban:kind
- gml:Polygon / gml:Point + gml:posList / gml:pos

GDML 与 urban.geojson 同源，Stage 6 只读 urban.gdml/urban.geojson，不在合成阶段新增地物。

## 5. 自检

| 检查项 | 值 |
|---|---|
| 三城面积 | 5.53 / 7.45 / 9.02 km² |
| 放大倍数 | 3.59 / 3.34 / 3.61 |
| 2.5–4× | 通过 |
| 形态互异 | 通过（45° 半岛 / 单轴度假村 / 大网格港城） |
| 分区 | 13 个 district |
| 地块 | 15 个 parcel（7 resort/parking + 1 port industrial + 7 block） |
| 陡坡断头路 | 20 |
| GDML 有效 XML | 通过（xml.etree 可解析；51 个 feature） |

## 6. 输出

- 03_urban/urban.gdml（GML 3.2，EPSG:3310）
- 03_urban/urban.geojson（同源，供 Stage 6 读取）
- validation/stage3_stats.json

## 7. 已知限制

- Las Venturas 的城市面包含机场/沙漠边缘，路网密度 7.2 km/km²，低于 SF/LS 的 20+；这是“单轴带 + 超大街区”形态的结果，不是缺失街区。
- San Fierro 的 45° 层只在市中心 900 m 内占 30.5%，全城为 17.9%，因为半岛西部大道网是 0°/90°；这符合旧金山“45° downtown + 正交 avenues”的真实叠加，而非全城单一网格。
- 城市边界由密度阈值 + 目标面积校准，包含少量非建设用地（机场/公园），没有再按用地类型细分。

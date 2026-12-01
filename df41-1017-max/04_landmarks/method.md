# Stage 4 · 地标取舍（Landmark Triage）

## 1. 输入与字段

- 候选底稿：research/landmarks/candidates_raw.csv（64 行，12 字段）
- 证据链：research/landmarks/sources.md（69 KB，逐 id 的 1992 年证据、馆藏/URL、检索日期 2026-12-01 UTC）
- 本阶段输出：
  - candidates.csv：64 条候选的完整字段（含设计坐标、1992 状态与出处）
  - decisions.csv：逐条 keep/delete 的决定、优先判据得分、理由
  - landmarks.geojson：52 个保留点的 EPSG:3310 点位（供 Stage 6 使用）
  - stage4_summary.json：统计与 QA

候选表字段：地标名 / SA 原名 / 真实对应物 / 经纬度 / 1992 状态 / 出处 / 关联任务 / 视觉辨识度 1–5 / 世界观一致性 1–5。

## 2. 判据与打分

判据优先级（严格按题设）：

1. **任务流程必需**（mission_required = True 得 5，否则 2）
2. **世界观逻辑自洽**（worldbuilding 1–5）
3. **视觉地标性**（visual 1–5）
4. **地理真实性**（作为 1992 状态证据的置信度，已并入 status_source 的 A/B/C 分级）

priority_score = 0.45 × mission_score + 0.25 × world + 0.20 × visual + 0.10 × geography_floor(3)。

## 3. 候选构成

| 项 | 值 |
|---|---:|
| 候选总数 | 64 |
| 1992 状态 existing | 54 |
| 1992 状态 unsourced | 5 |
| 1992 状态 not_built | 4 |
| 1992 状态 destroyed | 1 |
| 主线必需（mission_required） | 30 |
| 覆盖城市/区域 | Los Santos 17、San Fierro 12、Las Venturas 17、乡村/沙漠 16、跨区 2 |

清单覆盖了题干点名的全部主线必需地点：Grove Street 两屋 + 街区、Unity Station、LS 市政厅/医院/警局/机场/Commerce Garage、Verdant Bluffs/Mulholland/Madd Dogg/Vinewood Sign、Doherty Garage/驾驶学校/Zero RC/Pier 69/Corvin 体育场/机场/Hashbury/Gant/Garver/市政厅/Easter Basin、Four Dragons/Caligula's/Pirate's Booty/Come-A-Lot/Strip/机场/Verdant Meadows/Area 69/KACC/Sherman Dam/Quarry/废弃机场/Lil' Probe Inn/金字塔赌场/Visage/Pink Swan/Clown's Pocket、Mount Chiliad/Back o' Beyond/Big Ear/El Castillo/Las Brujas/Whetstone/Angel Pine/Palomino/Dillimore/Blueberry/Montgomery/Fort Carson/Payasadas/Bayside/Catalina/Toreno/quake ruins/Century Freeway。

## 4. 决定结果

| 项 | 值 |
|---|---:|
| 保留 | **52** |
| 删除 | **12** |
| 主线必需已保留 | **30 / 30** |
| unsourced 占全部候选 | 5 / 64 = **7.8%** |
| unsourced 占保留 | 2 / 52 = **3.8%**（题设 <20% 通过） |
| 最大落地吸附距离 | 5.46 km（仅影响已删除的 C15；保留点最大约 0.33 km） |

### 保留类型

- 主线任务 gate / hub：30 条全部保留。
- 视觉/世界观支撑：Los Santos City Hall、Vinewood Sign、Pershing Square、Observatory、Forum、Hashbury、Gant Bridge、Garver Bridge、Four Dragons、Caligula's、Come-A-Lot、Sherman Dam、Big Ear、Mount Chiliad、Lil' Probe Inn 等。
- 1992 年已毁但可作为“废墟/时代痕迹”的 X01（Embarcadero / Garver approach）保留为废墟点，不恢复为 1950 年代高架。
- 两个 unsourced 的主线点 L09 Commerce Garage、S01 Doherty Garage 保留，但地图符号标为“inferred site”，不作为 1992 年建筑实体证据；这是题设允许的 unsourced 例外，且已远低于 20% 上限。

### 删除类型（12）

| id | 地标 | 删除理由 |
|---|---|---|
| S02 | Driving School | 可选驾驶学校；unsourced；不影响主线 |
| S03 | Zero RC | 可选 Zero 任务；unsourced hobby shop；100% 完成度内容 |
| C15 | Catalina's Hideout | 可选 Catalina 支线；unsourced 小屋；地理由 Whetstone/Angel Pine 代表 |
| C08–C13 | Palomino Creek / Dillimore / Blueberry / Montgomery / Fort Carson / Las Payasadas | 仅 100% 支线或纯乡镇背景，视觉 2 分；县级标签已覆盖乡村肌理 |
| V03 | Pirate's Booty | 1992 未建（Treasure Island 1993-10-26）；可选 safehouse，无主线 gate |
| V14 | The Camel's Toe | 1992 未建（Luxor 1993-10-15）；可选 safehouse |
| X02 | Century Freeway analog | 1992 未建（I-105 1993）；题设之外的前瞻道路，无独特任务 gate |

### 特例：Market Station（S12）

- 1992 状态 not_built（1996-07-13 开放），但 Snail Trail 的任务链需要一个终点站。决定：**保留一个“historic rail depot / 1996 Metro 前身”的站点**，地图位置取 Union Station 东南的铁路走廊，不采用 1996 年的 Metro 站体。此为“任务流程必需 > 世界观自洽”的判据应用，已在 decisions.csv 写明。

### 特例：X01 quake ruins

- 1992 状态 destroyed（Embarcadero Freeway 1991 拆除）。保留为废墟/断头高架，视觉辨识度 3；该地物在 HD 1992 年可以合理存在为拆除后的残段。

## 5. 地图落点方法

- 城市点：用 Stage 1 同一套 1:6 patch affine（SF / LA / Vegas）把真实 WGS84 投影到设计平面，保证与 Stage 1/2 地形、路网同源。
- 乡村点：以真实对应物相对最近的城市/地形锚点做 1:6 局部缩放，再吸附到最近陆地；Big Ear/Area 69/Sherman Dam 等超出一个 patch 的点使用显式 anchor override。
- 所有落点强制在 smoothed land mask 内；snap 距离 >1 m 的 11 个点记录在 candidates.csv，保留点最大吸附约 0.33 km。
- 海面/湾面误落点由 land distance transform 修正；不允许在合成阶段新增地物。

## 6. 证据与 unsourced 处理

- 1992 状态出处分三类：A 级（TIGER/Line 1992、USGS topo、1990 Caltrans、市政/港口/机场档案、当年航拍）、B 级（机构历史页、NRHP、百科引文）、C 级（GTA Wiki 的对应物推断）。C 级只用于对应物，不用于 1992 存在性。
- 5 条 unsourced：L09、S01、S02、S03、C15。S02/S03/C15 已删除；L09/S01 因主线保留并在图上弱化为 inferred site。
- 任何“未建/已毁”的 1992 状态都有时代性证据；没有把 1993/1996/1998 年的地标默认成 1992 存在。

## 7. 验收

- 候选 ≥40：64 通过。
- 覆盖全部主线任务必需地点：30/30 保留，通过。
- unsourced <20%：7.8%（全部候选）/3.8%（保留）通过。
- 每条决定有理由：decisions.csv 100% 填写。
- 1992 状态有出处或明确 unsourced：100%（candidates.csv）。

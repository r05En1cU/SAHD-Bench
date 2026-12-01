# 05 · 世界观转换规则 / Naming（Stage 5）

> 输入：research/naming/sa_places.csv（168 条）、research/naming/notes.md（43 KB）、research/landmarks 证据包、1992 TIGER/Caltrans 参考。
> 输出原则：HD 世界观是 **1992 年 3D 宇宙 San Andreas 的 HD 重建**，不是 GTA V 的 2013 年 continuity。GTA V 只作为 HD 风格先例；1992 年的地图、任务、地名体系必须能自洽解释。

## 1. 总政策（Policy P）

1. **故事优先**：SA 六幕主线链路不变：Los Santos（开场/归乡）→ Red/Flint/Whetstone 乡村 → San Fierro → Tierra Robada/Bone 沙漠 → Las Venturas → 回 Los Santos/Grove Street。地名可以改，任务触发地点和交通门禁不能断。
2. **HD 已证名冻结**：San Andreas、Los Santos、San Fierro、Las Venturas、Los Santos County、Grove Street、Vinewood、Mount Chiliad、Red County、Flint County、Bone County 属于 HD 宇宙或地图已建立的专名，原则上 keep。
3. **可解释的命名层级**：真实加州/内华达地名不是被“抹掉”，而是被 1992 年加州—内华达的 **西班牙土地授予层 + 盎格鲁乡村层 + 工业/交通/冷战层 + 媒体品牌层 + 原住民地形层** 重新编码。每条 rename 必须能给出语言或地图逻辑。
4. **地图可读性**：非故事性、重复、玩笑型或与真实地理冲突的名字，合并（merge）或删除标签（delete），但地物本身可以在图上保留。
5. **证据分级**：GTA Wiki 的 “appears to be based on” 只是 B/C 级推断；TIGER/Line 1992、USGS 地形图、1990 Caltrans 地图、当年市政/航拍档案是 A 级。没有 A 级证据的 1992 状态标 unsourced，不默认存在。

## 2. 三类处理（以及第四类删除）

| 处理 | 数量 | 定义 | 典型 |
|---|---:|---|---|
| **沿用 keep** | **137** | 已由 HD 世界观、系列品牌或地图传统锁定；或与真实对应物不冲突且故事需要 | San Andreas、Los Santos、San Fierro、Las Venturas、Grove Street、Vinewood、Mount Chiliad、Red/Flint/Bone County、Ammu-Nation、Cluckin' Bell |
| **重命名 rename** | **18** | 原名有语法错误、重复词干、标签类型错误、语气/尺度不适配 HD 地图；或与真实地理冲突 | Los Flores→Las Flores；El Quebrados→Los Quebrados；Verdant Bluffs→Fern Dell；Windy Windy Windy Windy Street→Corkscrew Street |
| **合并 merge** | **7** | 一个真实地物被 SA 拆成多个标签，HD 只保留一个可读标签 | Julius Thruway N/S/E/W→Julius Thruway；Blueberry Acres→Blueberry；四座 San Andreas Sound 桥→Colorado Crossing |
| **删除 delete** | **6** | 非故事、重复、纯玩笑或与真实地理/HD canon 冲突的标签；地物可在图上保留但不标注 | San Andreas County（消防车贴花伪县）、San Andreas Sound（无真实对应的人工 act-gate 水体）、Hilltop Farm、Hampton Barns、North Rock、Cock Rock |

> 168 条逐条 CSV 见 research/naming/sa_places.csv；下文只列全部 rename/merge/delete，keep 只列地图主标签。

## 3. 命名规则（R1–R8）

- **R1 冻结层**：HD 已证名、系列品牌、Grove Street 等故事情感锚点不改。
- **R2 真实层**：真实加州/内华达地名按 1992 年当地语言习惯处理；西班牙语地名做性/数一致（Los Flores→Las Flores；Valle Ocultado→Valle Oculto；El Quebrados→Los Quebrados）。
- **R3 地形层**：以真实地形类型命名，不造“奇幻地名”：Valle Oculto、Fern Dell、Laurel Hill、Inspiration Point、Calico Junction。
- **R4 道路层级词法**：高速立交 = Interchange；地面交叉 = Intersection；乡村公路交叉 = Junction；桥梁 = Bridge/Crossing；Parkway/Thruway/Freeway 按功能使用。
- **R5 去重词干**：一个城市内不得同时出现两个同词干主标签（Verdant Bluffs→Fern Dell 以保留 Verdant Meadows；Juniper Hill→Laurel Hill 以保留 Juniper Hollow）。
- **R6 标签预算**：市中心 1.2–1.6 km 半径内主标签 ≤ 8；全图地名标签 ≤ 45；玩笑/重复词不进入主标签。
- **R7 原住民地形层**：在不与 R1 冲突的荒野/山脉，允许 Tongva/Tataviam/Chumash/Yokuts 语源地名，作为 HD 地图的深层命名层；不用于城市/任务点。
- **R8 真实名称例外**：真实品牌/机构名（如 Caltrans 的公路编号）仅作为数据元数据，不直接作为 HD 地图标签；地图使用 R1–R7 生成的 HD 名称。

## 4. rename 全表（18）

| SA 原名 | 类型 | HD 名 | 规则/理由 |
|---|---|---|---|
| Mulholland Intersection | 道路节点 | **Mulholland Interchange** | R4：高速立交用 Interchange |
| Commerce | 区 | **Civic Center** | R3/R6：真实 Commerce 是另一个城市；此区实为市政中心 |
| Verdant Bluffs | 区 | **Fern Dell** | R5：保留故事必需的 Verdant Meadows |
| Los Flores | 区 | **Las Flores** | R2：西班牙语阴性复数 |
| Juniper Hill | 区 | **Laurel Hill** | R5：保留 Juniper Hollow |
| Windy Windy Windy Windy Street | 街道 | **Corkscrew Street** | R6：四重重复的玩笑名不进地图 |
| Pilson Intersection | 道路节点 | **Pilson Interchange** | R4 |
| Blackfield Intersection | 道路节点 | **Blackfield Interchange** | R4/R5 |
| Hanky Panky Point | 观景点 | **Inspiration Point** | R3/R6：保留观景功能，语气适配 HD |
| Montgomery Intersection | 道路节点 | **Montgomery Junction** | R4：乡村公路交叉 |
| Flint Intersection | 道路节点 | **Flint Junction** | R4 |
| Whetstone-Flint County Creek | 水系 | **Whetstone Creek** | R4/R6：跨县双名超标签预算 |
| El Quebrados | 镇 | **Los Quebrados** | R2：GTA Wiki 亦指出原名为语法错误 |
| Valle Ocultado | 地形 | **Valle Oculto** | R2 |
| Robada Intersection | 道路节点 | **Robada Junction** | R4 |
| East Bone County Town (unnamed) | 聚落 | **Calico Junction** | R5/R6：为无名聚落提供真实风格名 |
| Conference Center | 地标 | **Convention Center** | R3：美式标准用法 |
| Downtown Square | 广场 | **Union Plaza** | R5：Downtown 已作区名 |

## 5. merge（7）与 delete（6）

### merge
- **Julius Thruway**（N/S/E/W 四段）→ 一个 Julius Thruway 标签，分段属性保留在道路数据里。
- **Blueberry Acres** → Blueberry；农田作为 Blueberry 的 field 纹理。
- **Bayside Marina** → Bayside；码头作为 Bayside 的港池。
- **The Mako Span / Fallow Bridge / Martin Bridge / Frederick Bridge** → **Colorado Crossing**（一座跨河/湖公路桥）；铁路桥并入 Brown Streak Railroad，不单独标注。

### delete
- **San Andreas County**：与五县 canon 冲突，且来源是消防车贴花；HD 用 Los Santos County / Venturas County 与五个 SA 县。
- **San Andreas Sound**：真实加州/内华达没有对应水体，是 3D 宇宙的 act-gate 人工海；HD 以 **Colorado River / Lake Mead 一线** 做东部门禁，删除该水体标签。
- **Hilltop Farm / Hampton Barns / North Rock / Cock Rock**：非故事、重复或纯玩笑，不进入主标签；地形/地物保留。

## 6. 三城与五县（SA → 真实 → HD）

| SA | 真实母本 | HD 名 | 处理 | 备注 |
|---|---|---|---|---|
| Los Santos | Los Angeles Basin | **Los Santos** | keep | HD canon；故事 Acts 1/6 |
| San Fierro | San Francisco Bay | **San Fierro** | keep | HD canon；Act 3 |
| Las Venturas | Las Vegas Valley | **Las Venturas** | keep | HD canon；Act 5 |
| Red County | rural San Joaquin / Sierra foothills | **Red County** | keep | 农业/森林；Blueberry, Dillimore, Palomino Creek |
| Flint County | Sierra foothills / Mother Lode | **Flint County** | keep | Angel Pine, Flint Junction |
| Whetstone | Big Sur / Santa Lucia backcountry | **Whetstone** | keep | Mount Chiliad, Angel Pine 西侧 |
| Bone County | Mojave / Nevada desert | **Bone County** | keep | Fort Carson, Las Payasadas, Verdant Meadows |
| Tierra Robada | Sierra Nevada / Lake Tahoe–Mead | **Tierra Robada** | keep | Bayside, Valle Oculto, Sherman Dam |
| （无） | Clark County, NV | **Venturas County** | 新增 | HD 以 Las Venturas 城市县对应 Clark County；与 Bone/Tierra Robada 并存 |

> Blaine County 是 GTA V 的 HD 县名，但它覆盖的是 2013 年南圣安地列斯沙漠；HD 1992 地图不将 Bone County 改名为 Blaine，以免把 1992 任务地理误接到 2013 continuity。可在世界观注释里作为“后来的改名/俗称”出现，不作主标签。

## 7. 公路与河流的 HD 命名

真实 TIGER/Line 1992 的 route 编号只保留为数据属性（route_1992），不直接上海图标签。地图使用 SA 已建立的交通地名系统：

| HD 名称 | 类型 | 走向/功能 | 对应真实参考 |
|---|---|---|---|
| **Julius Thruway** | Interstate 环线 | Los Santos 都会区外环，承担过境交通 | I-405 / I-710 组合 |
| **Los Santos Freeway** | Interstate 放射线 | LS 市中心—东郊—沙漠方向 | I-10 / I-5 东段 |
| **Mulholland Freeway** | Interstate 放射线 | LS 西北—Vinewood—山谷 | US-101 / I-5 北段 |
| **San Fierro Highway** | US Highway | San Fierro—半岛—南部海岸 | US-101 |
| **Gant Bridge Approach** | US Highway 引道 | 跨湾口连接 San Fierro 与北岸 | US-101 / Golden Gate |
| **Las Venturas Highway** | Interstate | Las Venturas—南部沙漠—Los Santos | I-15 |
| **Harry Gold Parkway** | US Highway | Las Venturas Strip 东侧—Bone County—北部沙漠 | US-95 |
| **Robada Parkway** | State Route | Tierra Robada 湖—山口的风景线 | SR-28 / US-50 |
| **Whetstone Creek / Flint River / Red River / Bone Dry Wash / Los Santos River / Venturas Wash / Mojave River** | 水系 | 由 Stage 1 DEM 汇流命名；不改变流向与出口 | DEM flow accumulation |

> 河流名不直接使用真实河名，避免把 Sacramento/San Joaquin 等真实地理强行塞进虚构岛；但每条河保留 real counterpart 注记（见 hydro.geojson 的 basin_id 与 01 报告）。

## 8. 地标命名与 Stage 4 对齐

- 52 个保留地标使用 Stage 4 的 proposed HD name；其中 30 个主线必需点全部保留。
- 地标名与地图标签遵循同一条预算：主标签优先主线必需 + 视觉 5；其余在 06 阶段用编号/小字。
- 四个 1992 年未建/已毁案例：Treasure Island（Pirate's Booty）、Luxor（Camel's Toe）、1996 Market Station、1993 Century Freeway 的处理见 Stage 4 decisions.csv；其中 Market Station 因主线 Snail Trail 保留为“1992 年 historic rail depot / 1996 Metro 前身”的替代，不改变任务链。

## 9. 故事流程与门禁（必须自洽）

1. **Act 1 Los Santos**：CJ 抵达 LSX → Grove Street → 主线至 The Green Sabre。
2. **Act 2 乡村**：Red/Flint/Whetstone；Angel Pine、Blueberry、Dillimore 等地名保留/合并；Catalina 支线可选。
3. **Act 3 San Fierro**：Doherty Garage（S01，unsourced 但保留）→ Pier 69 / Gant Bridge / Easter Basin。
4. **Act 4 沙漠**：Tierra Robada + Bone County；Verdant Meadows 机场、Area 69、Sherman Dam、Toreno Ranch。
5. **Act 5 Las Venturas**：Four Dragons、Caligula's、Strip、Airport、Hunter Quarry。
6. **Act 6 回 Los Santos**：Grove Street、Madd Dogg mansion、Vinewood、End of the Line。
- **东部门禁**：San Andreas Sound 删除后，HD 以 **Colorado River / Lake Mead / Sherman Dam** 作为沙漠—内华达的天然边界；通过桥梁/坝顶公路进入 Las Venturas，配合通缉等级与 Verdant Meadows 飞行解锁。
- **不得改动的 20 个名字**（guard list）：San Andreas、Los Santos、San Fierro、Las Venturas、Grove Street、Vinewood、Mount Chiliad、Red County、Flint County、Bone County、Tierra Robada、Whetstone、Angel Pine、Blueberry、Dillimore、Palomino Creek、Fort Carson、Las Payasadas、Bayside、Verdant Meadows。

## 10. 1992 年时代性登记（与 Stage 4 一致）

- 1992 年已存在：Four Dragons、Caligula's、Come-A-Lot、The Visage、The Pink Swan、The Clown's Pocket、Verdant Meadows、Area 69、Sherman Dam、Hunter Quarry、Los Santos Forum、Union Station、Golden Gate、Ferry Building、Alcatraz、Hoover Dam、Las Vegas Strip、McCarran Field。
- 1992 年未建/未开放：Treasure Island（1993-10-26）、Luxor（1993-10-15）、Market Station Metro（1996）、I-105 Century Freeway（1993）、Adventuredome（1993）、Bellagio fountains（1998）。HD 地图不以这些为 1992 主标签；对应 SA 任务点用 1992 年替代物或删除（见 decisions.csv）。
- 已毁/已改：Embarcadero Freeway（1991 拆除）→ 只作为“quake ruins / Garver Bridge approach”废墟保留；Pershing Square 采用 1993–94 Legorreta 设计前的 1992 状态；Candlestick / Parker Center 1992 尚存（拆除在后）。

## 11. 需要签字的取舍

1. 删除 San Andreas Sound，以东部门禁替代。
2. Market Station 保留为 1992 historic depot（不采用 1996 Metro 站体）。
3. 删除 Treasure Island / Luxor / Century Freeway 的 1992 主标签。
4. Venturas County 作为 Clark County 的 HD 对应新增。
5. Blaine County 不作 1992 主标签。
6. 原住民地形层只用于荒野，不用于城市/任务点。
7. 三处 San Fierro 玩笑名（Corkscrew Street / Union Plaza / Laurel Hill）按 R6 处理。

> 通过判据：keep/rename/merge/delete 四类均有明确规则与逐条 CSV；三城与五县保持故事链；1992 年状态与 Stage 4 的 sourced 结论一致；地图标签预算可执行（Stage 6 验收）。

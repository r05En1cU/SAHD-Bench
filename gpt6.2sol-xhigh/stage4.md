# 04｜地标候选、取舍与任务覆盖

**通过。** 先落盘 [候选表](<landmark-candidates.csv>)、核对哈希与来源（[检查记录](<stage4-candidate-check.json>)），再落盘 [逐条取舍](<landmark-decisions.csv>) 和 [地标矢量](<landmarks.geojson>)。85 个候选：82 个具有存在性证据、1 个完工形制在 1992 尚未建成、2 个未证实，unsourced 为 **2.35%**。保留 81 个落在岛上的标记；1 个只保留为图外剧情地点；其余 3 个删除。未证实的 Snake Farm 和筹码厂如因任务保留，只是同功能虚构设施，表和地图样式都不将其当作有史实证据的 1992 对应物。

状态描述的是**真实母本**（有时只证明街网、土地用途或时期建筑类型），不把虚构建筑、内景、人物和事件当作实体史料。每条非 unsourced 行均带图件、档案或原始 1992 地理记录的来源定位。使用 Census 原档时注明原图编码 TLID 或 LAND；另有 [F57 地标核查表](<stage4-tiger-landmarks.csv>) 和 [1992 官方字段](https://www2.census.gov/geo/tiger/TIGER1992/Documentation/CHAPTER6.txt)，可复验具名设施与 NAD27→WGS84 坐标。候选经纬度是母本锚点，矢量坐标是虚构岛上的设计落点，二者不等同。

取舍使用数字权重 1000×任务需要 + 40×世界观一致性 + 6×视觉识别 + 1×地理适配，前高优先级分值覆盖所有后项差值；另排除不服务任务的时代错位。落点受干陆、既存道路及港区边界约束；保留故事功能优先于原位压缩后的对位精度。海事地点标记在上岸接近点，不额外增造航母、地下图或桥面。

[任务—地点索引](<mission-coverage.csv>) 可追至 [105 项故事目录](<stage4-mission-manifest.json>)（91 项进程条目含序章／过场，14 项可选支线，原作拼写）；303 个原作地点角色作为任务文本保留。州图上的设施按可读尺度保留固定地点和场地簇：同街区的多门口、屋顶、房间、脚本目标常对应同一场地簇的不同玩法角色，移动列车、载具和开放路线不伪造为静态建筑。强化跨章链有：

- **Snail Trail：** Doherty → Cranberry → Market Station → Santa Maria Yacht Harbor；不混淆 Unity Station。
- **Highjack：** Toreno's Ranch → Garver Bridge 走廊 → Doherty Garage；**Vertical Bird：** Mulholland → The Panopticon → Easter Basin Naval Yard → Valle Ocultado → Verdant Meadows。
- **Saint Mark’s Bistro：** Las Venturas 机场承担离州与回程；Liberty City 餐厅在剧情索引保留，州图不画外州餐厅。Catalina 依旧能按玩家选择顺序完成四抢，不把资料清单顺序当作关卡强制。

[质量记录](<stage4-check.json>)；复验：python stage4_verify.py。地图不宣称复原所有室内平面、脚本路线或原作平行时间线。

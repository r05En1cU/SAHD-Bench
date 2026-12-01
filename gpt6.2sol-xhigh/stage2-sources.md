# 02｜道路源档核验与授权口径

这里记录阶段 2 的史料核验、1992 图版缺口和实际采用的委托方授权口径。后续道路已完成独立验收，参见 [stage2.md](<stage2.md>)。

| 要求 | 核验结果 |
|---|---|
| TIGER/Line 1992（三城、县道） | **已取得原版。** [Census 原版目录](https://www2.census.gov/geo/tiger/TIGER1992/) 的 [README](https://www2.census.gov/geo/tiger/TIGER1992/Readme.txt) 明确为 1992 年原 CD 内容转装县 ZIP。20 县文件 CRC 有效，F51/F52 版本号为 0005（[官方记录说明](https://www2.census.gov/geo/tiger/TIGER1992/Documentation/CHAPTER2.txt)）。覆盖湾区、洛杉矶、Clark NV 及乡村母本。已逐县解码 902,104 条道路链；原始 NAD27 使用固定 NOAA CONUS 网格转换。详见[解析程序](<stage2_tiger.py>)和[来源清单](<stage2-tiger-provenance.json>)。 |
| 1990 人口普查 | **已取得。** [官方 STF1A 档案](https://www2.census.gov/census_1990/STF1A_ASCII/) 解码 CA/NV 的 6,127 个 census tract/BNA，人口、陆地面积两个字段在逐县及两州汇总都复核相等。[密度数据](<stage2-population.csv>)、[溯源](<stage2-population-provenance.json>)。 |
| 现代候选网 | **已取得，尚未稀疏化。** [Census TIGER/Line 2025 ROADS](https://www2.census.gov/geo/tiger/TIGER2025/ROADS/) 的五县用于历史对照，已索引 247,132 条机动车道路候选；必须先有历史链证据、再过 1990 人口密度筛选。不是最终道路数据，无 OSM 全量。[来源和验证](<stage2-modern-provenance.json>)。 |
| Caltrans 1992 州际／州道图 | **未找到可核验为 1992 图版的原图。** 已下载 [Caltrans 1992 交通量年报](https://libraryarchives.metro.net/DPGTL/CalDOT/traffic-volumes-on-the-california-state-highways/1992-caltrans-traffic-volumes-on-california-state-highways.pdf#page=4)（1992 统计年度数据，1993 年 7 月出版，PDF SHA-256 3ce3eb18b8ab4be5a02910c009420a135d902fe92b48955e8068a441f0c07e64）。序言注明随书附有州道路编号地图；[扫描第 251 页](https://libraryarchives.metro.net/DPGTL/CalDOT/traffic-volumes-on-the-california-state-highways/1992-caltrans-traffic-volumes-on-california-state-highways.pdf#page=251) 为州际／州道全州地图、标 ©1990 CALTRANS；[第 252 页](https://libraryarchives.metro.net/DPGTL/CalDOT/traffic-volumes-on-the-california-state-highways/1992-caltrans-traffic-volumes-on-california-state-highways.pdf#page=252) 含湾区和洛杉矶详图，封面直接印 State Highway Map 1990。不是可默认当年的 1992 图版。 |

额外排查：[国会图书馆 1990 Caltrans 地图著录](https://lccn.loc.gov/98680808/marcxml) 与 [Rumsey 正面](https://archive.org/details/dr_state-highway-map-1990-6354002) / [背面](https://archive.org/details/dr_verso-state-highway-map-1990-6354003) 交叉印证 1990 图版；[出版序列参考](https://jmichaelsmith.net/california-official-maps/) 列 1990、1994，并非两年间一定没有其他发行物的证据。[1992 年 AAA 地图](https://lccn.loc.gov/92686112/marcxml) 并非 Caltrans，[Stanford 1992–1994 Contra Costa 图组](https://searchworks.stanford.edu/view/8485378) 也不能在未见图面年份／全区域覆盖的情况下充作要求的原图。

**替代口径已获委托方明确授权。** 使用“1992 TIGER/Line 几何 + Caltrans 1992 交通量/里程正文 + 原附 1990 图（仅作路号和分级参考）”。1990 图上线路只有获得 1992 道路链与实际通车断面/交通量支持才能进入 1992 骨架；没证据的路段保留缺口，绝不把 1990 图标作 1992 图。本页是来源核验，不代表设计道路已通过整体验收。

# 01｜地形、水文与验收

**通过。** EPSG:3310；图幅仍为 4,200 × 3,200 参照像素，4 m/px；数值分析采用 16 m DEM 栅格（4 × 4 参照像素）。最终干陆 **111.748864 km²**，其中主岛 **108.130816 km²**；主岛最长轴 **16.416546 km**，州域干陆相当于任务所用 SA 与 GTA V 分母的 **8.04×、1.40×**。山顶 756.92 m，非原地点实测海拔。

## 母本与变换

- [AWS Mapzen Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) 公开真实高程瓦片；以[数据源标头规则](https://github.com/tilezen/joerd/blob/master/docs/data-sources.md#source-headers)记每瓦片的原始数据。主要陆地母本为 USGS NED，海岸补用 NED 综合地形测深，例如 [Golden Gate](https://elevation-tiles-prod.s3.amazonaws.com/geotiff/12/654/1582.tif)、[Suisun](https://elevation-tiles-prod.s3.amazonaws.com/geotiff/12/660/1578.tif)（2010 湾区综合测深），和 [Vegas](https://elevation-tiles-prod.s3.amazonaws.com/geotiff/12/737/1606.tif)、[LA](https://elevation-tiles-prod.s3.amazonaws.com/geotiff/12/702/1635.tif)（USGS NED）。[清单](<stage1-provenance.json>) 含实际 URL、ETag、源标头与 SHA-256。
- 六片为旧金山湾、洛杉矶盆地、拉斯维加斯谷地、Sierra Nevada、Big Sur 海岸山地、Suisun／萨克拉门托–圣华金三角洲。先把真实锚点转入 EPSG:3310，再旋转、压缩、以径向权重拼接高程。外岛形由超椭圆控制并随真实高程微调；湾、港、三角洲再由真实地形测深切入。边缘压低、垂直压缩、接缝混合，不是原地复原；外缘不是逐段照搬加州海岸。变换见 [地形程序](<stage1.py>) 和瓦片清单。
- 高程分带为 0、25、75、150、280、450、650、900、1600 m 分界，实际最高处低于 900 m；数值范围按面记录。不画手工等高线。

## 层与复算

| 文件 | 内容 |
|---|---|
| [terrain.geojson](<terrain.geojson>) | 主岛／离岛、高程带、海岸线、湾口／内湾剖面、半岛轴和横剖、断崖段、三角洲水道见证线；按 layer 属性拆分。 |
| [hydro.geojson](<hydro.geojson>) | 洼地湖、顺下游河段、源头、汇流点、海口点。河段带起终栅格坐标、下一河段 ID、共同海口 ID、阶次和汇水面积。 |
| [dem_raw.tif](<dem_raw.tif>) / [dem.tif](<dem.tif>) | 设计变换后的原始和水文校正 DEM；洪泛填洼至溢流高程，并在平水面使用可复算的最小 float32 降阶。 |
| [flow.tif](<flow.tif>) / [spill.tif](<spill.tif>) | 方向（ESRI D8）、总汇流量、无湖到海汇流量、湖 ID、河道掩膜、海水掩膜；另有无数值降阶的精确溢流高程。 |
| [hillshade.png](<hillshade.png>) | 由已锁定 DEM 计算的透明坡面明暗，北起顺时针方位 315°、高度角 42°；非卫星影像，不含透视。 |
| [stage1-check.json](<stage1-check.json>) | 实测统计及独立回读验收。 |

重建：在工作目录用含 numpy、scipy、rasterio、shapely、pyproj、requests、Pillow 的 Python 先运行 python stage1.py，再运行 python stage1_export.py。复验已有产物：python stage1_export.py --verify。湖泊至少 0.03 km²、深度至少 1 m；选出 21 个、共 1.725 km²。河网以 0.250112 km² 到海且不穿湖的上游集水面积起画，源头是达到该阈值的设计图源头，不标成加州实际泉眼。湖泊可有细小集水路径，显示河段只选不断线的到海链，不把未绘的小水道当作已导出河流。

## 关卡自检

1. **海岸。** 湾口宽 **569.9 m**，内湾水面剖面 **4,994.4 m**，两段均端点落岸。半岛轴 **1,191.0 m**，两个剖面两侧均通外海。三角洲有 **432 m / 64 m** 两个通海支汊剖面，之间为 **352 m** 低地。Marin Headlands 母本断崖最长连续见证段 **496 m**（离岸 32 m 内至少升高 18 m）。
2. **河流。** **137 段、95 源、42 汇流、53 个海口和 53 个连通分量**。逐条走到海口；**6,371** 个离散边均严格沿实存 D8 流向下降，不离开连续汇流路径跨越分水岭。最小降阶是模型数值坡，不是实地可分辨的坡差。
3. **洼地。** 湖矢量回栅格与湖 ID 相等，湖底严格低于溢流面；高程带与干陆矢量回栅格均精确重合。最大填洼 32.10 m，数值降阶累计最大 0.0021 m。局限是拼接产生的部分洼地及源分辨率，不把它们解释为 1992 年加州历史湖岸。

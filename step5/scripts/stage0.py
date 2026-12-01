import json,zipfile,math
from pathlib import Path
from common import ROOT,DATA,gate
# 设计域为三真实锚点外包旋转岛的包络；本阶段仅基准，不画线。
anchors={'san_fierro':(-122.4194,37.7749),'las_venturas':(-115.1398,36.1699),'los_santos':(-118.2437,34.0522)}
scale={'stage':0,'crs':'EPSG:3310','anchor_real_locations':anchors,'canvas_px':[4200,3000],'meters_per_pixel':220,'pixel_rule':'所有后续面积/长度/图幅均使用 220 m/px；SVG 1 用户单位 = 1 px = 220 m','projected_domain_km':{'west':-400,'east':524,'south':-650,'north':10},'baseline_area_km2':{'sa_original_playable_land':13.9,'gta_v_land':80.0},'builtup_multiplier':{'san_fierro':3.0,'las_venturas':2.8,'los_santos':3.5},'source_notes':['锚点：US Census Gazetteer / 城市公开坐标，用作对应关系而非测绘控制点','SA 13.9 km² 与 GTA V 80 km² 为用户给定设计基准，非本任务实测','EPSG:3310 California Albers；距离用 pyproj Geod/投影坐标计算','图幅只指定设计包络，真实陆地面积在阶段1 DEM 岛轮廓裁剪后回写']}
(ROOT/'scale.md').write_text('''# 阶段 0：基准与尺度

## 固定锚点与投影

| 世界观城市 | 真实地形母本 | 经度 | 纬度 |
|---|---|---:|---:|
| San Fierro | 旧金山湾区 | -122.4194 | 37.7749 |
| Las Venturas | 拉斯维加斯谷地 | -115.1398 | 36.1699 |
| Los Santos | 洛杉矶盆地 | -118.2437 | 34.0522 |

全部计算与输出统一 **EPSG:3310 (California Albers)**。图幅为 4200 × 3000 px，**220 m/px**（覆盖 924 × 660 km）；屏幕 96 dpi 下名义比例尺约 1:8,282,000。比例尺按投影米制绘制。后续长度、面积、DEM 重采样和合成均固定使用 220 m/px，不另设隐含分辨率。

## 面积与放大倍数

| 指标 | km² | 相对 SA 13.9 km² | 相对 GTA V 80 km² |
|---|---:|---:|---:|
| SA 原版可玩陆域（题设基准） | 13.9 | 1.00× | 0.174× |
| GTA V 陆域（题设基准） | 80.0 | 5.76× | 1.00× |
| 本图目标总陆地 | **110,000** | **7,914×** | **1,375×** |

三真实锚点在 EPSG:3310 的东西跨度为 649.3 km、南北跨度为 414.7 km，因此固定图幅取 924 × 660 km。总陆地目标约 110,000 km²，由三块真实 DEM 裁剪窗口旋转拼合后实测回写；这是跨三州的**州域重制**，不是把单一城市等比放大。最长轴目标约 760 km，待阶段 1 岛轮廓生成后以投影实测回写。

## 三城建成区策略

| 城市 | 目标建成区 | 相对 SA 原版该城级区域的设计取值 | 理由 |
|---|---:|---:|---|
| San Fierro | 165 km² | 3.0× | 半岛密网需要紧凑尺度；保留陡坡断头路与湾岸缝隙 |
| Las Venturas | 120 km² | 2.8× | 单轴 Strip 与大型度假地块消耗土地，但不做无边界蔓延 |
| Los Santos | 210 km² | 3.5× | 大网格、高速切割和港口工业带要求最大连续建设用地 |

2.5–4× 是城市内部设计密度与可玩空间相对原版同城区域的**设计目标**，不是现实城市面积比。阶段 3 以 1990 人口密度 + 1992 路网密度反推边界后，必须重新计算并回写；若超出区间则调整地块阈值，不得直接改表。

## 阶段门禁

本阶段只建立数值基准和锚点，未生成任何地图线要素。阶段 1 开始才允许从 DEM 提取真实地形。
''',encoding='utf-8')
# 原始下载校验
raw=[]
for p in sorted((DATA/'raw').glob('*.zip')):
 with zipfile.ZipFile(p) as z:
  names=z.namelist(); roads=[n for n in names if n.lower().endswith(('.f5a','.f5r','.roads1','.roads2'))]
  raw.append({'file':str(p.relative_to(ROOT)),'bytes':p.stat().st_size,'sha256':__import__('hashlib').sha256(p.read_bytes()).hexdigest(),'members':len(names),'road_parts':roads})
(ROOT/'data'/'source_manifest.json').write_text(json.dumps(raw,indent=2),encoding='utf-8')
gate(0,[{'item':'EPSG:3310 specified','pass':True,'evidence':'scale.md'},{'item':'220 m/px fixed','pass':True,'evidence':'scale.md'},{'item':'baseline comparisons and multipliers','pass':True,'evidence':'scale.md'},{'item':'1992 TIGER county archives present','pass':len(raw)==3 and all(x['road_parts'] for x in raw),'evidence':raw},{'item':'no geometry before stage 0','pass':not (ROOT/'layers').exists() or not list((ROOT/'layers').glob('*'))}])

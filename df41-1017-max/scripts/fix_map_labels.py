p=r'D:\SAHD-Bench\df41\scripts\build_map.py'
s=open(p,encoding='utf-8').read()
s=s.replace("def try_label(x,y,text,size,weight='normal',color=None,italic=False,family='sans',letter=None,halo=True):\n    w=len(text)*size*(0.58 if family=='sans' else 0.60)",
            "def try_label(x,y,text,size,weight='normal',color=None,italic=False,family='sans',letter=None,halo=True):\n    w=len(text)*(size*(0.60 if family=='sans' else 0.63)+(letter or 0))")
# reorder label generation block: easiest replace whole block from label_svg=[] to marker_svg=[]
start=s.find("label_svg=[]")
end=s.find("# draw markers")
block=s[start:end]
newblock='''label_svg=[]
# city labels first (highest priority)
for text,kmx,kmy,size in CITY_LABELS:
    label_svg.append(try_label(kmx*1000/PX, MAPH-kmy*1000/PX, text, size, weight='700',color=COL['label'],family='serif',letter=1.5))
# water labels
for text,kmx,kmy,size in WATER_LABELS:
    label_svg.append(try_label(kmx*1000/PX, MAPH-kmy*1000/PX,text,size,italic=True,color=COL['water_label'],family='serif'))
# region labels
for text,kmx,kmy in REGION_LABELS:
    if text in ('PACIFIC OCEAN',): continue
    label_svg.append(try_label(kmx*1000/PX, MAPH-kmy*1000/PX, text, 15, weight='600',color=COL['muted'],family='sans',letter=1.6))
# road labels
for text,(ex,ny),sub in ROAD_LABELS:
    x,y=xy_map(ex,ny)
    label_svg.append(try_label(x,y-10,text,14,weight='600',color='#7d3a26',family='sans',letter=1.0))
    label_svg.append(try_label(x,y+15,sub,10.5,weight='500',color='#7d3a26',family='sans',letter=0.6))
# river labels
for text,(ex,ny) in RIVER_LABELS:
    x,y=xy_map(ex,ny)
    label_svg.append(try_label(x,y,text,12,italic=True,color='#2c647b',family='serif'))
# landmark labels
for rid,(short,(ox,oy)) in LABEL_IDS.items():
    f=landmark_by_id.get(rid)
    if not f: continue
    x,y=xy_map(*f['geometry']['coordinates'])
    size=12 if not f['properties'].get('mission_required') else 12.5
    label_svg.append(try_label(x+ox,y+oy,short,size,weight='600' if f['properties'].get('mission_required') else '500',
        color='#493a2d' if f['properties'].get('mission_required') else '#6b5a46',family='sans'))
'''
s=s[:start]+newblock+s[end:]
# band stroke + stronger fills
s=s.replace('stroke="{c}" stroke-width="0.3"','stroke="#b8a68c" stroke-width="0.35" opacity="0.55"')
# local roads darker/wider
s=s.replace('stroke="{COL["local"]}" stroke-width="0.55" opacity="0.85"','stroke="#a99a82" stroke-width="0.62" opacity="0.9"')
# urban fill stronger
s=s.replace('fill-opacity="0.30" stroke="{COL["urban_edge"]}"','fill-opacity="0.34" stroke="{COL["urban_edge"]}"')
# remove L14/L17/S07/V04 labels from dict by string edits
for key in ["'L14':('Observatory',(0,16)),", "'L17':('Forum',(0,-16)),", "'S07':('Hashbury',(0,16)),", "'V04':('Come-A-Lot',(0,-16)),"]:
    s=s.replace(key,"")
open(p,'w',encoding='utf-8').write(s)
print('patched map labels')

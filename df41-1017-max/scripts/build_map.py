
# -*- coding: utf-8 -*-
"""Stage 6: compose map.svg from validated Stage 1-4 layers only."""
import json, os, sys, math, base64, io
import numpy as np
from shapely.geometry import shape, Polygon, MultiPolygon, LineString, Point
from PIL import Image
sys.path.insert(0,r'D:\SAHD-Bench\df41\scripts')
from lib_terrain import PX,W,H,E0,N0,INTERIM
ROOT=r'D:\SAHD-Bench\df41'; OUT=os.path.join(ROOT,'06_map'); os.makedirs(OUT,exist_ok=True)
MAPW,MAPH=W,H
SIDEBAR=430; PADX=40; PADY=80
TOTALW=MAPW+SIDEBAR+PADX*2; TOTALH=MAPH+PADY*2
# colors
COL={
 'ocean':'#17313c','ocean2':'#1b3a46','land':'#e8e1cf','coast':'#f4ecd8','coast_dark':'#6f604b',
 'band0':'#e8e4d5','band1':'#e3e0cc','band2':'#dedcc3','band3':'#d8d4b9','band4':'#d3c8a8',
 'band5':'#d0bb99','band6':'#cbaE8c','band7':'#c5a286','band8':'#b79a8b','band9':'#d8ccc4',
 'urban':'#b9a68d','urban_edge':'#8b755b','district':'#6f5a43','parcel':'#c7a05a','port':'#6b8b98',
 'river':'#3b7b91','river_main':'#245c74','lake':'#4f8ca2','lake_edge':'#2e6074',
 'local':'#b8ab95','county':'#8e7250','state':'#d8a23d','us':'#cf6a2e','interstate':'#a83228',
 'casing':'#3a2d24','label':'#2f2a24','muted':'#6f6251','water_label':'#6f9aac',
 'cliff':'#7b5f43','paper':'#f3ecdc','panel':'#f7f0e1','panel_line':'#d5c7ae'
}
STATE_COL={'Interstate':'#a83228','US Highway':'#cf6a2e','State Route':'#d8a23d','County Road':'#8e7250','Local':'#b8ab95'}

def load(name): return json.load(open(os.path.join(ROOT,name),encoding='utf-8'))
terrain=load('01_terrain/terrain.geojson')['features']
hydro=load('01_terrain/hydro.geojson')['features']
roads=load('02_roads/roads.geojson')['features']
urban=load('03_urban/urban.geojson')['features']
landmarks=load('04_landmarks/landmarks.geojson')['features']

def xy(e,n): return ((e-E0)/PX,(n-N0)/PX)
def xy_map(e,n): return ((e-E0)/PX, H-(n-N0)/PX)
def ring_path(coords):
    pts=[xy_map(x,y) for x,y in coords]
    if not pts: return ''
    return 'M'+' '.join(f'{x:.1f},{y:.1f}' for x,y in pts)+'Z'
def geom_path(geom):
    if geom['type']=='Polygon': return ''.join(ring_path(ring) for ring in geom['coordinates'])
    if geom['type']=='MultiPolygon':
        return ''.join(ring_path(ring) for poly in geom['coordinates'] for ring in poly)
    return ''
def line_path(coords):
    pts=[xy_map(x,y) for x,y in coords]
    return 'M'+' '.join(f'{x:.1f},{y:.1f}' for x,y in pts)
def geom_line(geom):
    if geom['type']=='LineString': return line_path(geom['coordinates'])
    if geom['type']=='MultiLineString': return ''.join(line_path(l) for l in geom['coordinates'])
    return ''

# hillshade RGBA (row0 north for embed)
z=np.load(os.path.join(INTERIM,'terrain_smooth.npy')).astype(np.float32)
water=np.load(os.path.join(INTERIM,'water_smooth.npy')).astype(bool)
az=315.0; alt=35.0; ve=3.0
gy,gx=np.gradient(z*ve,PX,PX)
slope=np.arctan(np.hypot(gx,gy)); aspect=np.arctan2(-gx,gy)
azr=np.radians(360-az+90); altr=np.radians(alt)
hs=np.clip(np.sin(altr)*np.cos(slope)+np.cos(altr)*np.sin(slope)*np.cos(azr-aspect),0,1)
alpha=np.clip(((1-hs)**1.25)*105,0,110).astype(np.uint8); alpha[water]=0
rgba=np.zeros((H,W,4),np.uint8); rgba[...,0]=24; rgba[...,1]=20; rgba[...,2]=16; rgba[...,3]=alpha
buf=io.BytesIO(); Image.fromarray(np.flipud(rgba),'RGBA').save(buf,format='PNG',optimize=True)
hs_b64=base64.b64encode(buf.getvalue()).decode('ascii')

# gather paths
def by_layer(fs,layer): return [f for f in fs if f['properties'].get('layer')==layer]
land_feats=by_layer(terrain,'land'); band_feats=by_layer(terrain,'elevation_band'); water_feats=by_layer(terrain,'water')
coast_feats=by_layer(terrain,'coastline'); cliff_feats=by_layer(terrain,'coastal_cliff')
rivers=by_layer(hydro,'river'); mainr=by_layer(hydro,'river_main'); lakes=by_layer(hydro,'lake')
urban_areas=by_layer(urban,'urban_area'); districts=by_layer(urban,'urban_district'); parcels=by_layer(urban,'urban_parcel'); deadends=by_layer(urban,'steep_dead_end')

def paths_for(fs,pred=None):
    out=[]
    for f in fs:
        if pred and not pred(f): continue
        p=geom_path(f['geometry']) if f['geometry']['type'] in ('Polygon','MultiPolygon') else geom_line(f['geometry'])
        if p: out.append(p)
    return ''.join(out)

# band groups
band_groups={}
for f in band_feats:
    c=f['properties'].get('fill','#e8e4d5')
    band_groups.setdefault(c,[]).append(geom_path(f['geometry']))
# labels
CITY_LABELS=[('SAN FIERRO',6.6,11.4,30),('LAS VENTURAS',23.4,12.3,30),('LOS SANTOS',13.2,6.0,30)]
REGION_LABELS=[
 ('RED COUNTY',11.2,9.2),('FLINT COUNTY',7.6,16.6),('WHETSTONE',5.0,4.0),('BONE COUNTY',20.0,8.6),
 ('TIERRA ROBADA',19.2,17.4),('THE BADLANDS',15.0,16.9),("BACK O' BEYOND",3.5,6.6),
 ('MOUNT CHILIAD',13.0,18.0),('BIG EAR',22.8,18.2),('EL CASTILLO',25.2,9.1),
 ('SAN FIERRO BAY',8.0,14.2),('THE DELTA',9.5,18.4),('PACIFIC OCEAN',2.2,19.6),('LOS SANTOS BAY',15.8,2.1),
 ('VENTURAS DESERT',26.4,6.1),('LOS SANTOS HILLS',10.8,9.8)]
WATER_LABELS=[('San Fierro Bay',7.2,13.3,17),('The Delta',9.3,18.2,15),('Pacific Ocean',2.0,19.8,16),('Lake Mead',26.5,14.0,14)]
ROAD_LABELS=[
 ('San Andreas Freeway',(E0+10500,N0+8500),'I-5'),('Las Venturas Highway',(E0+19300,N0+9800),'I-15'),('Harry Gold Parkway',(E0+18500,N0+15300),'US-95'),
 ('Julius Thruway',(E0+11600,N0+4300),'Interstate'),('Los Santos Freeway',(E0+15300,N0+7300),'Interstate')]
RIVER_LABELS=[
 ('Los Santos River',(E0+9500,N0+3300)),('Venturas Wash',(E0+18500,N0+14200)),('Mojave River',(E0+26000,N0+8000)),('San Fierro Creek',(E0+6200,N0+9800))]
LABEL_IDS={
 'L03':('Grove Street',(0,-14)),'L04':('Unity Station',(0,14)),'L05':('Civic Center',(0,-16)),'L08':('LSX',(0,16)),
 'L11':('Mulholland Dr',(0,16)),'L12':('Madd Dogg Mansion',(0,-16)),'L15':('Vinewood Sign',(0,-16)),
 'S01':('Doherty Garage',(0,-16)),'S04':('Pier 69',(0,16)),
 'S08':('Gant Bridge',(0,-18)),'S10':('SF City Hall',(0,16)),'V01':('Four Dragons',(0,-16)),'V02':("Caligula's Palace",(0,16)),
 'V05':('The Strip',(0,16)),'V06':('LV Airport',(0,-16)),'V10':('Sherman Dam',(0,-18)),
 'V08':('Area 69',(0,16)),'V07':('Verdant Meadows',(0,-16)),'V11':('Hunter Quarry',(0,16)),
 'C01':('Mount Chiliad',(0,-18)),'C03':('Big Ear',(0,16)),'C05':('Las Brujas',(0,-16)),'C07':('Angel Pine',(0,16)),
 'C14':('Bayside',(0,16)),'C16':('Toreno Ranch',(0,-16)),'C04':('El Castillo',(0,-16))
}
landmark_by_id={f['properties']['id']:f for f in landmarks}

# label collision
placed=[]
def overlaps(box):
    for b in placed:
        if not (box[2]<b[0] or box[0]>b[2] or box[3]<b[1] or box[1]>b[3]): return True
    return False
def try_label(x,y,text,size,weight='normal',color=None,italic=False,family='sans',letter=None,halo=True):
    w=len(text)*(size*(0.60 if family=='sans' else 0.63)+(letter or 0))
    h=size*1.2
    for ox,oy in [(0,0),(0,-h*0.9),(0,h*0.9),(w*0.55,0),(-w*0.55,0),(w*0.5,-h*0.8),(-w*0.5,h*0.8)]:
        bx=x+ox-w/2; by=y+oy-h/2; box=(bx,by,bx+w,by+h)
        if bx<4 or by<4 or bx+w>MAPW-4 or by+h>MAPH-4: continue
        if overlaps(box): continue
        placed.append(box)
        st=f'font-family:{family};font-size:{size}px;font-weight:{weight};'
        if italic: st+='font-style:italic;'
        if letter: st+=f'letter-spacing:{letter}px;'
        txt=text.replace('&','&amp;').replace('<','&lt;')
        halo_attr=f'stroke="#f6efdf" stroke-width="{max(2,size*0.10):.1f}" paint-order="stroke" stroke-linejoin="round" ' if halo else ''
        return f'<text x="{x+ox:.1f}" y="{y+oy+size*0.34:.1f}" text-anchor="middle" style="{st}fill:{color}" {halo_attr}>{txt}</text>'
    return ''
label_svg=[]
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
# draw markers
marker_svg=[]
for f in landmarks:
    x,y=xy_map(*f['geometry']['coordinates'])
    pr=f['properties']
    if pr.get('mission_required'):
        # star
        pts=[]
        for i in range(10):
            ang=-math.pi/2+i*math.pi/5; r=7 if i%2==0 else 3.0
            pts.append(f'{x+r*math.cos(ang):.1f},{y+r*math.sin(ang):.1f}')
        marker_svg.append(f'<polygon points="{" ".join(pts)}" fill="#a83228" stroke="#f6efdf" stroke-width="1.4"/>')
    else:
        marker_svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.0" fill="#f4ead5" stroke="#5c4d3c" stroke-width="1.3"/>')

# build svg
parts=[]
parts.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{TOTALW}" height="{TOTALH}" viewBox="0 0 {TOTALW} {TOTALH}">')
parts.append('<defs>')
parts.append('<style>text{dominant-baseline:middle;} .halo{} </style>')
parts.append('</defs>')
parts.append(f'<rect width="{TOTALW}" height="{TOTALH}" fill="{COL["paper"]}"/>')
# map group translated
parts.append(f'<g id="map_frame" transform="translate({PADX},{PADY})">')
parts.append(f'<rect x="0" y="0" width="{MAPW}" height="{MAPH}" fill="{COL["ocean"]}"/>')
parts.append(f'<g id="terrain_land">')
for f in land_feats:
    p=geom_path(f['geometry'])
    if p: parts.append(f'<path d="{p}" fill="{COL["land"]}" fill-rule="evenodd"/>')
parts.append('</g>')
parts.append('<g id="terrain_elevation_bands">')
for c,ps in band_groups.items():
    parts.append(f'<path d="{"".join(ps)}" fill="{c}" fill-rule="evenodd" stroke="#b8a68c" stroke-width="0.35" opacity="0.55"/>')
parts.append('</g>')
# water re-fill (bays/holes) - draw only water features with area < 400 km2? ocean background already; draw all as blue, but ocean polygon covers map maybe; use all
parts.append('<g id="hydro_water">')
for f in water_feats:
    p=geom_path(f['geometry'])
    if p: parts.append(f'<path d="{p}" fill="{COL["ocean2"]}" fill-rule="evenodd"/>')
parts.append('</g>')
parts.append(f'<g id="terrain_relief"><image x="0" y="0" width="{MAPW}" height="{MAPH}" href="data:image/png;base64,{hs_b64}" opacity="0.92"/></g>')
parts.append('<g id="terrain_coastline">')
for f in coast_feats:
    p=geom_line(f['geometry'])
    if p: parts.append(f'<path d="{p}" fill="none" stroke="{COL["coast"]}" stroke-width="1.8"/>')
parts.append('</g>')
parts.append('<g id="terrain_coastal_cliff">')
for f in cliff_feats:
    p=geom_line(f['geometry'])
    if p: parts.append(f'<path d="{p}" fill="none" stroke="{COL["cliff"]}" stroke-width="2.0" stroke-dasharray="2 3" opacity="0.8"/>')
parts.append('</g>')
# urban
parts.append('<g id="urban_area">')
for f in urban_areas:
    p=geom_path(f['geometry'])
    if p: parts.append(f'<path d="{p}" fill="{COL["urban"]}" fill-opacity="0.34" stroke="{COL["urban_edge"]}" stroke-width="1.2" fill-rule="evenodd"/>')
parts.append('</g>')
parts.append('<g id="urban_districts">')
for f in districts:
    p=geom_path(f['geometry'])
    if p: parts.append(f'<path d="{p}" fill="none" stroke="{COL["district"]}" stroke-width="0.8" stroke-dasharray="4 5" opacity="0.55"/>')
parts.append('</g>')
parts.append('<g id="urban_parcels">')
for f in parcels:
    p=geom_path(f['geometry']); kind=f['properties'].get('kind','')
    fill=COL['port'] if 'port' in kind else COL['parcel']
    parts.append(f'<path d="{p}" fill="{fill}" fill-opacity="0.42" stroke="{COL["urban_edge"]}" stroke-width="0.5"/>')
parts.append('</g>')
parts.append('<g id="steep_dead_ends">')
for f in deadends:
    x,y=xy_map(*f['geometry']['coordinates'])
    parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.2" fill="#6d5841"/>')
parts.append('</g>')
# lakes
parts.append('<g id="hydro_lakes">')
for f in lakes:
    p=geom_path(f['geometry'])
    if p: parts.append(f'<path d="{p}" fill="{COL["lake"]}" stroke="{COL["lake_edge"]}" stroke-width="1.0" fill-rule="evenodd"/>')
parts.append('</g>')
# rivers
parts.append('<g id="hydro_rivers">')
for f in rivers:
    p=geom_line(f['geometry'])
    if p: parts.append(f'<path d="{p}" fill="none" stroke="{COL["river"]}" stroke-width="0.7" opacity="0.85"/>')
parts.append('</g>')
parts.append('<g id="hydro_rivers_main">')
for f in mainr:
    p=geom_line(f['geometry'])
    if p: parts.append(f'<path d="{p}" fill="none" stroke="{COL["river_main"]}" stroke-width="1.7" stroke-linecap="round"/>')
parts.append('</g>')
# roads by class
road_groups={}
for f in roads:
    road_groups.setdefault(f['properties']['class'],[]).append(f)
for cls,gid in [('Local','roads_local'),('County Road','roads_county'),('State Route','roads_state'),('US Highway','roads_us'),('Interstate','roads_interstate')]:
    parts.append(f'<g id="{gid}">')
    fs=road_groups.get(cls,[])
    if cls=='Local':
        parts.append(f'<path d="{"".join(geom_line(f["geometry"]) for f in fs)}" fill="none" stroke="#a99a82" stroke-width="0.62" opacity="0.9"/>')
    elif cls=='County Road':
        parts.append(f'<path d="{"".join(geom_line(f["geometry"]) for f in fs)}" fill="none" stroke="{COL["county"]}" stroke-width="1.0"/>')
    elif cls=='State Route':
        parts.append(f'<path d="{"".join(geom_line(f["geometry"]) for f in fs)}" fill="none" stroke="#f8f1e0" stroke-width="3.6"/><path d="{"".join(geom_line(f["geometry"]) for f in fs)}" fill="none" stroke="{COL["state"]}" stroke-width="2.0"/>')
    elif cls=='US Highway':
        parts.append(f'<path d="{"".join(geom_line(f["geometry"]) for f in fs)}" fill="none" stroke="#f8f1e0" stroke-width="4.4"/><path d="{"".join(geom_line(f["geometry"]) for f in fs)}" fill="none" stroke="{COL["us"]}" stroke-width="2.7"/>')
    elif cls=='Interstate':
        parts.append(f'<path d="{"".join(geom_line(f["geometry"]) for f in fs)}" fill="none" stroke="#f8f1e0" stroke-width="5.6"/><path d="{"".join(geom_line(f["geometry"]) for f in fs)}" fill="none" stroke="{COL["interstate"]}" stroke-width="3.4"/>')
    parts.append('</g>')
# structures overlay
parts.append('<g id="roads_structures">')
for f in roads:
    pr=f['properties']; p=geom_line(f['geometry'])
    if pr.get('treatment')=='tunnel': parts.append(f'<path d="{p}" fill="none" stroke="#4c3a2b" stroke-width="1.2" stroke-dasharray="7 7" opacity="0.7"/>')
    if pr.get('bridge'): parts.append(f'<path d="{p}" fill="none" stroke="#f8f1e0" stroke-width="1.6" stroke-dasharray="2 5" opacity="0.9"/>')
parts.append('</g>')
# landmarks + labels
parts.append('<g id="landmarks">'+''.join(marker_svg)+'</g>')
parts.append('<g id="labels">'+''.join([s for s in label_svg if s])+'</g>')
# north arrow + scale bar inside map
nx,ny=MAPW-95,70
parts.append(f'<g id="north_arrow" transform="translate({nx},{ny})"><path d="M0,-38 L12,16 L0,8 L-12,16 Z" fill="#f3ecdc" stroke="#5d4e3e" stroke-width="1.2"/><text x="0" y="34" text-anchor="middle" style="font-family:sans;font-size:13px;letter-spacing:2px;fill:#f3ecdc">N</text></g>')
# scale bar
sx,sy=60,MAPH-55; km5=5000/PX; seg=1000/PX
parts.append(f'<g id="scale_bar"><rect x="{sx}" y="{sy}" width="{km5}" height="9" fill="#17313c" stroke="#f3ecdc" stroke-width="1"/>')
for i in range(5):
    if i%2==0: parts.append(f'<rect x="{sx+i*seg}" y="{sy}" width="{seg}" height="9" fill="#f3ecdc"/>')
parts.append(f'<text x="{sx}" y="{sy-10}" style="font-family:sans;font-size:12px;fill:#f3ecdc">0</text><text x="{sx+km5}" y="{sy-10}" text-anchor="end" style="font-family:sans;font-size:12px;fill:#f3ecdc">5 km</text>')
parts.append(f'<text x="{sx}" y="{sy+28}" style="font-family:sans;font-size:11px;fill:#cdbfa9">12.5 m/px · 1:150,000 @300dpi · EPSG:3310</text></g>')
# frame border
parts.append(f'<rect x="0" y="0" width="{MAPW}" height="{MAPH}" fill="none" stroke="#d5c7ae" stroke-width="2"/>')
parts.append('</g>')  # map_frame
# sidebar
SBX=PADX+MAPW+20
parts.append(f'<g id="sidebar">')
parts.append(f'<rect x="{SBX}" y="{PADY}" width="{SIDEBAR}" height="{MAPH}" fill="{COL["panel"]}" stroke="{COL["panel_line"]}" stroke-width="1"/>')
tx=SBX+28
parts.append(f'<text x="{tx}" y="{PADY+62}" style="font-family:serif;font-size:40px;font-weight:700;letter-spacing:3px;fill:#2f2a24">SAN ANDREAS</text>')
parts.append(f'<text x="{tx}" y="{PADY+92}" style="font-family:sans;font-size:14px;letter-spacing:3px;fill:#7d3a26">HD WORLD RECONSTRUCTION · 1992</text>')
parts.append(f'<text x="{tx}" y="{PADY+118}" style="font-family:sans;font-size:13px;fill:#5c4d3e">圣安地列斯州 · HD 世界观重制 / 州域地图设计</text>')
parts.append(f'<line x1="{tx}" y1="{PADY+138}" x2="{SBX+SIDEBAR-28}" y2="{PADY+138}" stroke="#d5c7ae"/>')
# stats
stats=[('Island land','378.7 km²'),('Longest axis','27.67 km'),('Built-up (3 cities)','22.0 km²'),('Map scale','1:150,000 @300 dpi'),('Grid','12.5 m / px')]
yy=PADY+172
for k,v in stats:
    parts.append(f'<text x="{tx}" y="{yy}" style="font-family:sans;font-size:12px;fill:#7b6a56">{k}</text><text x="{SBX+SIDEBAR-28}" y="{yy}" text-anchor="end" style="font-family:sans;font-size:12px;fill:#2f2a24">{v}</text>')
    yy+=24
# legend
yy+=22
parts.append(f'<text x="{tx}" y="{yy}" style="font-family:sans;font-size:13px;letter-spacing:2px;fill:#2f2a24">LEGEND / 图例</text>'); yy+=24
def leg_line(color,width,label,y):
    parts.append(f'<line x1="{tx}" y1="{y}" x2="{tx+42}" y2="{y}" stroke="{color}" stroke-width="{width}"/>')
    parts.append(f'<text x="{tx+56}" y="{y}" style="font-family:sans;font-size:12px;fill:#3c3328">{label}</text>')
for i,(cls,lab,w) in enumerate([('Interstate','Interstate',3.4),('US Highway','US Highway',2.7),('State Route','State Route',2.0),('County Road','County Road',1.0),('Local','Local / street',0.55)]):
    leg_line(STATE_COL[cls],w,lab,yy+i*23)
# bridge/tunnel samples
leg_line('#4c3a2b',1.2,'Tunnel (dashed)',yy+5*23)
leg_line('#3b7b91',1.7,'River / main stem',yy+6*23)
yy+=7*23+8
# terrain swatches
parts.append(f'<text x="{tx}" y="{yy}" style="font-family:sans;font-size:12px;fill:#3c3328">Elevation bands / 高程带 (m)</text>'); yy+=10
band_colors=[COL['band0'],COL['band1'],COL['band2'],COL['band3'],COL['band4'],COL['band5'],COL['band6'],COL['band7'],COL['band8'],COL['band9']]
bw=32
for i,c in enumerate(band_colors):
    parts.append(f'<rect x="{tx+i*bw}" y="{yy}" width="{bw}" height="12" fill="{c}" stroke="#b9a98e" stroke-width="0.4"/>')
parts.append(f'<text x="{tx}" y="{yy+26}" style="font-family:sans;font-size:10px;fill:#6f6251">0</text><text x="{tx+5*bw}" y="{yy+26}" text-anchor="middle" style="font-family:sans;font-size:10px;fill:#6f6251">250</text><text x="{tx+9*bw}" y="{yy+26}" text-anchor="end" style="font-family:sans;font-size:10px;fill:#6f6251">1500+</text>')
yy+=42
# urban swatches
parts.append(f'<rect x="{tx}" y="{yy-11}" width="42" height="14" fill="{COL["urban"]}" fill-opacity="0.34" stroke="{COL["urban_edge"]}"/><text x="{tx+56}" y="{yy}" style="font-family:sans;font-size:12px;fill:#3c3328">Urban area / 建成区</text>'); yy+=22
parts.append(f'<rect x="{tx}" y="{yy-11}" width="42" height="14" fill="{COL["parcel"]}" fill-opacity="0.42" stroke="{COL["urban_edge"]}"/><text x="{tx+56}" y="{yy}" style="font-family:sans;font-size:12px;fill:#3c3328">Resort / parking parcel</text>'); yy+=22
parts.append(f'<rect x="{tx}" y="{yy-11}" width="42" height="14" fill="{COL["port"]}" fill-opacity="0.42" stroke="{COL["urban_edge"]}"/><text x="{tx+56}" y="{yy}" style="font-family:sans;font-size:12px;fill:#3c3328">Port / industrial zone</text>'); yy+=28
# markers
parts.append(f'<polygon points="{tx+8},{yy-8} {tx+14},{yy} {tx+8},{yy+8} {tx+2},{yy}" fill="#a83228" stroke="#f6efdf"/><text x="{tx+56}" y="{yy}" style="font-family:sans;font-size:12px;fill:#3c3328">Mission-critical landmark</text>'); yy+=22
parts.append(f'<circle cx="{tx+8}" cy="{yy}" r="4" fill="#f4ead5" stroke="#5c4d3c"/><text x="{tx+56}" y="{yy}" style="font-family:sans;font-size:12px;fill:#3c3328">Context / visual landmark</text>'); yy+=32
# notes
parts.append(f'<text x="{tx}" y="{yy}" style="font-family:sans;font-size:11px;fill:#6f6251">Relief: SRTM 1″ DEM · azimuth 315°</text>'); yy+=16
parts.append(f'<text x="{tx}" y="{yy}" style="font-family:sans;font-size:11px;fill:#6f6251">altitude 35° · vertical exaggeration ×3</text>'); yy+=16
parts.append(f'<text x="{tx}" y="{yy}" style="font-family:sans;font-size:11px;fill:#6f6251">No perspective, no satellite imagery.</text>'); yy+=24
parts.append(f'<text x="{tx}" y="{yy}" style="font-family:sans;font-size:10px;fill:#7b6a56">DATA: SRTM 1″ (USGS/NASA) · TIGER/Line 1992</text>'); yy+=14
parts.append(f'<text x="{tx}" y="{yy}" style="font-family:sans;font-size:10px;fill:#7b6a56">1990 Census STF1 · Caltrans 1990 map</text>'); yy+=14
parts.append(f'<text x="{tx}" y="{yy}" style="font-family:sans;font-size:10px;fill:#7b6a56">Stages 0–5 validated · see 07_selfcheck.md</text>'); yy+=26
parts.append(f'<text x="{tx}" y="{yy}" style="font-family:sans;font-size:10px;fill:#9a8a74">Projection EPSG:3310 · origin E {E0:.0f}, N {N0:.0f}</text>')
parts.append('</g>')
parts.append('</svg>')
svg='\n'.join(parts)
with open(os.path.join(OUT,'map.svg'),'w',encoding='utf-8') as f: f.write(svg)
print('wrote map.svg',len(svg)/1e6,'MB')
# stats for selfcheck
print('layers', {k:len(v) for k,v in [('terrain',terrain),('hydro',hydro),('roads',roads),('urban',urban),('landmarks',landmarks)]})

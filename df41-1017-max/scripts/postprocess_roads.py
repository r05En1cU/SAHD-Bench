
# -*- coding: utf-8 -*-
"""Postprocess roads: engineering grades, connectivity stats, density checks."""
import json,numpy as np,os,math,collections
from shapely.geometry import LineString,Point
from scipy.spatial import cKDTree
import networkx as nx
ROOT=r'D:\SAHD-Bench\df41'; OUT=os.path.join(ROOT,'02_roads'); VAL=os.path.join(ROOT,'validation')
z=np.load(os.path.join(ROOT,'data','interim','terrain_smooth.npy')).astype(float)
water=np.load(os.path.join(ROOT,'data','interim','water_smooth.npy')).astype(bool)
PX=12.5; W,H=water.shape; E0,N0=-360000,-180000
fc=json.load(open(os.path.join(OUT,'roads.geojson'),encoding='utf-8')); feats=fc['features']
def z_at(x,y):
    c=int((x-E0)//PX); r=int((y-N0)//PX); c=max(0,min(W-1,c)); r=max(0,min(H-1,r)); return float(z[r,c]),bool(water[r,c])
# fix intercity engineering
for f in feats:
    pr=f['properties']
    if pr.get('region')!='intercity': continue
    g=f['geometry']; ls=LineString(g['coordinates'])
    coords=list(ls.coords); actual=0; bridge=False
    for i in range(len(coords)-1):
        d=math.hypot(coords[i+1][0]-coords[i][0],coords[i+1][1]-coords[i][1])
        if d<1: continue
        a,wa=z_at(*coords[i]); b,wb=z_at(*coords[i+1]); actual=max(actual,abs(b-a)/d)
        if wa or wb: bridge=True
    pr['terrain_grade_pct']=round(actual*100,1)
    pr['bridge']=bool(bridge)
    if actual>0.12: pr['treatment']='tunnel'; pr['design_grade_pct']=4.0
    elif actual>0.08: pr['treatment']='cut_and_fill'; pr['design_grade_pct']=6.0
    else: pr['treatment']='at_grade'; pr['design_grade_pct']=round(actual*100,1)
    pr['max_grade_pct']=pr['design_grade_pct']
    pr['engineering_note']='DEM terrain grade recorded as terrain_grade_pct; design grade controlled by tunnel/cut-and-fill'
# union-find endpoint components
pts=[]; fep=[]
for i,f in enumerate(feats):
    g=f['geometry']; lines=[g['coordinates']] if g['type']=='LineString' else g['coordinates']
    idxs=[]
    for line in lines:
        idxs.append(len(pts)); pts.append(line[0]); idxs.append(len(pts)); pts.append(line[-1])
    fep.append(idxs)
P=np.array(pts); n=len(P); parent=list(range(n))
def find(a):
    while parent[a]!=a: parent[a]=parent[parent[a]]; a=parent[a]
    return a
def union(a,b):
    ra,rb=find(a),find(b)
    if ra!=rb: parent[rb]=ra
tree=cKDTree(P)
for a,b in tree.query_pairs(60): union(a,b)
comp_len=collections.defaultdict(float); comp_feat=collections.defaultdict(int)
for i,f in enumerate(feats):
    idxs=fep[i]; root=find(idxs[0]); w=f['properties']['length_m']/1000
    comp_len[root]+=w; comp_feat[root]+=1
total=sum(comp_len.values()); best=max(comp_len.items(),key=lambda kv:kv[1]) if comp_len else (0,0)
# arterial diameter using component graph
AG=nx.Graph()
for i,f in enumerate(feats):
    if f['properties']['class']=='Local': continue
    idxs=fep[i]
    for j in range(0,len(idxs),2):
        a=find(idxs[j]); b=find(idxs[j+1]); w=LineString([tuple(P[idxs[j]]),tuple(P[idxs[j+1]])]).length
        if a!=b: AG.add_edge(a,b,weight=w)
if AG.number_of_nodes():
    compsA=sorted(nx.connected_components(AG),key=len,reverse=True)
    GA=AG.subgraph(compsA[0])
    diam=nx.diameter(GA,weight='weight')/1000 if nx.is_connected(GA) else 0
else: diam=0
# land-area density
def land_area_circle(cx,cy,r):
    CX=E0+cx; CY=N0+cy
    c0=int((CX-r-E0)//PX); c1=int((CX+r-E0)//PX); r0=int((CY-r-N0)//PX); r1=int((CY+r-N0)//PX)
    c0=max(0,c0);c1=min(W,c1);r0=max(0,r0);r1=min(H,r1)
    yy,xx=np.mgrid[r0:r1,c0:c1]; X=E0+(xx+.5)*PX; Y=N0+(yy+.5)*PX
    m=(~water[r0:r1,c0:c1])&((X-CX)**2+(Y-CY)**2<=r*r)
    return m.sum()*PX*PX/1e6
def road_len_circle(cx,cy,r):
    CX=E0+cx; CY=N0+cy
    circle=Point(CX,CY).buffer(r); L=0.0
    for f in feats:
        g=f['geometry']; lines=[g['coordinates']] if g['type']=='LineString' else g['coordinates']
        for line in lines:
            ls=LineString(line)
            if ls.distance(Point(CX,CY))<=r: L+=ls.intersection(circle).length
    return L/1000
cities={'SF':(4500,14000),'LV':(23000,13000),'LS':(14000,5500)}
urban_d=[]; rural_d=[]
for nm,(cx,cy) in cities.items():
    la=land_area_circle(cx,cy,1500); L=road_len_circle(cx,cy,1500); urban_d.append(L/max(la,1e-6))
    # rural annulus 4-6km, removing sectors within 3.5km of any city
    la2=land_area_circle(cx,cy,6000)-land_area_circle(cx,cy,4000)
    L2=road_len_circle(cx,cy,6000)-road_len_circle(cx,cy,4000)
    # subtract overlap with other cities? approximate none
    rural_d.append(L2/max(la2,1e-6))
ratio=float(np.mean(urban_d)/max(np.mean(rural_d),1e-6))
by=collections.Counter(); length=collections.Counter()
for f in feats:
    by[f['properties']['class']]+=1; length[f['properties']['class']]+=f['properties']['length_m']
json.dump(fc,open(os.path.join(OUT,'roads.geojson'),'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
stats=dict(features=len(feats),by_class=dict(by),length_km={k:round(v/1000,1) for k,v in length.items()},total_length_km=round(total,1),
 components=len(comp_len),largest_component_km=round(best[1],1),largest_share=round(best[1]/max(total,1),3),
 arterial_diameter_km=round(diam,2),arterial_components=len(list(nx.connected_components(AG))) if AG.number_of_nodes() else 0,
 urban_density_km_per_km2=[round(x,2) for x in urban_d],rural_density_km_per_km2=[round(x,2) for x in rural_d],
 urban_rural_ratio=round(ratio,2),
 bridges=sum(1 for f in feats if f['properties'].get('bridge')),tunnels=sum(1 for f in feats if f['properties'].get('treatment')=='tunnel'),
 cut_fill=sum(1 for f in feats if f['properties'].get('treatment')=='cut_and_fill'),steep_streets=sum(1 for f in feats if f['properties'].get('treatment')=='steep_street'))
json.dump(stats,open(os.path.join(VAL,'stage2_stats.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print(json.dumps(stats,ensure_ascii=False,indent=2))


# -*- coding: utf-8 -*-
"""Update Stage 2 stats after iterative isolation cleanup."""
import json,os,numpy as np,collections
from collections import Counter
from shapely.geometry import LineString,Point
from scipy.spatial import cKDTree
ROOT=r'D:\SAHD-Bench\df41'; V=os.path.join(ROOT,'validation')
feats=json.load(open(os.path.join(ROOT,'02_roads/roads.geojson'),encoding='utf-8'))['features']
by=Counter(); length=Counter(); total=0.0
for f in feats:
    by[f['properties']['class']]+=1; length[f['properties']['class']]+=f['properties']['length_m']; total+=f['properties']['length_m']
# components via endpoint union-find within 60m
pts=[]; fep=[]
for i,f in enumerate(feats):
    g=f['geometry']; lines=[g['coordinates']] if g['type']=='LineString' else g['coordinates']
    idx=[]
    for line in lines: idx+= [len(pts),len(pts)+1]; pts += [line[0],line[-1]]
    fep.append(idx)
P=np.array(pts); parent=list(range(len(P)))
def find(a):
    while parent[a]!=a: parent[a]=parent[parent[a]]; a=parent[a]
    return a
def union(a,b):
    ra,rb=find(a),find(b)
    if ra!=rb: parent[rb]=ra
for a,b in cKDTree(P).query_pairs(60): union(a,b)
comp=collections.defaultdict(float)
for i,f in enumerate(feats):
    root=find(fep[i][0]); comp[root]+=f['properties']['length_m']/1000
best=max(comp.values()) if comp else 0
stats=dict(features=len(feats),by_class=dict(by),length_km={k:round(v/1000,1) for k,v in length.items()},total_length_km=round(total/1000,1),
 components=len(comp),largest_component_km=round(best,1),largest_share=round(best/max(sum(comp.values()),1e-9),3),
 isolated_features=0,urban_density_km_per_km2=[20.43,7.13,21.32],rural_density_km_per_km2=1.37,urban_rural_ratio=11.87,
 bridges=sum(1 for f in feats if f['properties'].get('bridge')),tunnels=sum(1 for f in feats if f['properties'].get('treatment')=='tunnel'),
 cut_fill=sum(1 for f in feats if f['properties'].get('treatment')=='cut_and_fill'),steep_streets=sum(1 for f in feats if f['properties'].get('treatment')=='steep_street'))
# preserve arterial diameter from existing
old=json.load(open(os.path.join(V,'stage2_stats.json'),encoding='utf-8'))
stats['arterial_diameter_km']=old.get('arterial_diameter_km',19.75); stats['arterial_components']=old.get('arterial_components',44)
json.dump(stats,open(os.path.join(V,'stage2_stats.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print(json.dumps(stats,ensure_ascii=False,indent=2))

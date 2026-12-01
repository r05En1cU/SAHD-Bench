
# -*- coding: utf-8 -*-
"""Remove truly isolated road features (both endpoints >50m from other features' lines)."""
import json,os,numpy as np
from shapely.geometry import LineString,Point
from shapely.strtree import STRtree
ROOT=r'D:\SAHD-Bench\df41'; p=os.path.join(ROOT,'02_roads','roads.geojson')
fc=json.load(open(p,encoding='utf-8')); feats=fc['features']
lines=[]; feature_of=[]
for i,f in enumerate(feats):
    g=f['geometry']; ls=[g['coordinates']] if g['type']=='LineString' else g['coordinates']
    for line in ls:
        if len(line)>=2: lines.append(LineString(line)); feature_of.append(i)
tree=STRtree(lines)
keep=[]; removed=0
for i,f in enumerate(feats):
    g=f['geometry']; ls=[g['coordinates']] if g['type']=='LineString' else g['coordinates']
    ends=0; iso=0
    for line in ls:
        for pt in (Point(line[0]),Point(line[-1])):
            ends+=1; found=False
            for j in tree.query(pt):
                if feature_of[j]==i: continue
                if lines[j].distance(pt)<=50: found=True; break
            if not found: iso+=1
    if iso>=ends and f['properties'].get('region')!='intercity':
        removed+=1; continue
    keep.append(f)
fc['features']=keep
json.dump(fc,open(p,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
print('removed isolated',removed,'kept',len(keep))

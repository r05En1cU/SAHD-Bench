
# -*- coding: utf-8 -*-
"""Iteratively remove road features with both endpoints >50m from any other feature line."""
import json,os
from shapely.geometry import LineString,Point
from shapely.strtree import STRtree
ROOT=r'D:\SAHD-Bench\df41'; p=os.path.join(ROOT,'02_roads','roads.geojson')
fc=json.load(open(p,encoding='utf-8'))
total_removed=0
for it in range(20):
    feats=fc['features']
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
    print('iter',it,'removed',removed)
    total_removed+=removed
    fc['features']=keep
    if removed==0: break
json.dump(fc,open(p,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
print('total removed',total_removed,'kept',len(fc['features']))

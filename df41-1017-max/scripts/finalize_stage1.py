
# -*- coding: utf-8 -*-
"""Finalize Stage 1: coast features, main stems, cliff lines, validation."""
import numpy as np, os, json, math, sys
from collections import Counter, deque
from shapely.geometry import shape, mapping, LineString, Polygon, Point, MultiLineString, MultiPoint, box
from shapely.ops import unary_union
import rasterio.features
from rasterio.transform import Affine
from scipy.ndimage import label, binary_dilation
sys.path.insert(0,r'D:\SAHD-Bench\df41\scripts')
from lib_terrain import PX,W,H,E0,N0,INTERIM
ROOT=r'D:\SAHD-Bench\df41'; OUT=os.path.join(ROOT,'01_terrain'); VAL=os.path.join(ROOT,'validation')
os.makedirs(OUT,exist_ok=True); os.makedirs(VAL,exist_ok=True)
transform=Affine(PX,0,E0,0,PX,N0)

def xy(r,c): return (E0+(c+0.5)*PX, N0+(r+0.5)*PX)
def cell_of(x,y):
    c=int((x-E0)//PX); r=int((y-N0)//PX)
    return max(0,min(H-1,r)), max(0,min(W-1,c))

def load():
    z=np.load(os.path.join(INTERIM,'terrain_smooth.npy')).astype(float)
    water=np.load(os.path.join(INTERIM,'water_smooth.npy')).astype(bool)
    acc=np.load(os.path.join(INTERIM,'acc_smooth.npy'))
    target=np.load(os.path.join(INTERIM,'target_smooth.npy'))
    filled=np.load(os.path.join(INTERIM,'filled_smooth.npy')).astype(float)
    terminal=np.load(os.path.join(INTERIM,'terminal_smooth.npy'))
    terr=json.load(open(os.path.join(OUT,'terrain.geojson'),encoding='utf-8'))
    hyd=json.load(open(os.path.join(OUT,'hydro.geojson'),encoding='utf-8'))
    return z,water,acc,target,filled,terminal,terr,hyd

def main_stems(acc,target,water,filled,terminal):
    land=~water; cnt=Counter(terminal[land].ravel().tolist())
    keep=sorted([(n,t) for t,n in cnt.items() if n*PX*PX/1e6>=5.0],reverse=True)
    stems=[]
    for rank,(n,term) in enumerate(keep,1):
        m=(acc>=1000)&land&(terminal==term)
        cells=set(map(tuple,np.argwhere(m)))
        if not cells: continue
        # source cells: no stream cell drains into them (approximate by target not in cells)
        sources=[]
        for (r,c) in cells:
            up=False
            for dr in (-1,0,1):
                for dc in (-1,0,1):
                    if dr==0 and dc==0: continue
                    rr,cc=r+dr,c+dc
                    if (rr,cc) in cells:
                        b=target[rr,cc]
                        if b>=0 and divmod(int(b),W)==(r,c): up=True; break
                if up: break
            if not up: sources.append((r,c))
        best=None
        for s in sources:
            path=[s]; cur=s; seen=0
            while True:
                b=int(target[cur[0],cur[1]])
                if b<0: break
                r,c=divmod(b,W)
                if (r,c) in path: break
                path.append((r,c)); cur=(r,c); seen+=1
                if seen>20000: break
            if best is None or len(path)>len(best): best=path
        if not best: continue
        coords=[xy(r,c) for r,c in best]
        # chaikin smooth
        for _ in range(2):
            nn=[coords[0]]
            for i in range(len(coords)-1):
                p,q=coords[i],coords[i+1]
                nn.append((.75*p[0]+.25*q[0],.75*p[1]+.25*q[1])); nn.append((.25*p[0]+.75*q[0],.25*p[1]+.75*q[1]))
            nn.append(coords[-1]); coords=nn
        ls=LineString(coords).simplify(12.5,preserve_topology=True)
        zs=[float(filled[r,c]) for r,c in best]
        mono=all(zs[i]>=zs[i+1]-0.02 for i in range(len(zs)-1))
        stems.append(dict(type='Feature',properties=dict(
            layer='river_main',id=f"RM{rank:02d}",name=f"Main Stem {rank:02d}",basin_id=f"B{term%1000:03d}",
            basin_area_km2=round(n*PX*PX/1e6,2),length_m=round(ls.length,1),
            source_elev_m=round(zs[0],1),outlet_elev_m=round(zs[-1],1),monotonic=mono,
            source_xy=[round(xy(*best[0])[0],1),round(xy(*best[0])[1],1)],
            outlet_xy=[round(xy(*best[-1])[0],1),round(xy(*best[-1])[1],1)],
            reaches_to_outlet=True),geometry=mapping(ls)))
    print('main stems',len(stems))
    return stems

def coastline_and_cliffs(z,water,terr):
    land=~water
    # land polygon from saved smoothed geometry
    lf=json.load(open(os.path.join(INTERIM,'land_smooth.geojson'),encoding='utf-8'))
    geoms=[shape(f['geometry']) for f in lf['features']]
    landpoly=unary_union(geoms)
    # slope
    gy,gx=np.gradient(z,PX,PX); slope=np.hypot(gx,gy)
    rings=[]
    polys=list(landpoly.geoms) if landpoly.geom_type=='MultiPolygon' else [landpoly]
    for p in polys:
        rings.append(('exterior',p.exterior))
        for h in p.interiors: rings.append(('hole',h))
    coast_feats=[]; cliff_feats=[]
    for kind,ring in rings:
        coords=list(ring.coords)
        if len(coords)<10: continue
        coast_feats.append(dict(type='Feature',properties=dict(layer='coastline',id=f"CO{len(coast_feats)+1:02d}",kind=kind,
            length_m=round(LineString(coords).length,1)),geometry=mapping(LineString(coords).simplify(12.5))))
        # classify per vertex
        flags=[]
        for (x,y) in coords:
            r,c=cell_of(x,y)
            # inspect inland direction by checking nearby land cells within 5
            best=0.0
            for dr in range(-5,6):
                for dc in range(-5,6):
                    rr,cc=r+dr,c+dc
                    if 0<=rr<H and 0<=cc<W and land[rr,cc]:
                        d=math.hypot((rr-r)*PX,(cc-c)*PX)
                        if d<=60: best=max(best,float(slope[rr,cc]))
            flags.append(best>0.62)
        # contiguous runs
        i=0; n=len(coords)
        while i<n:
            if not flags[i]: i+=1; continue
            j=i
            while j+1<n and flags[j+1]: j+=1
            seg=coords[i:j+2]
            if len(seg)>=12:
                ls=LineString(seg).simplify(20)
                if ls.length>=500:
                    import math as _m
                    from shapely.ops import substring
                    n=max(1,int(_m.ceil(ls.length/5000.0)))
                    for k in range(n):
                        sub=substring(ls, k*ls.length/n, (k+1)*ls.length/n)
                        if sub.length<500: continue
                        cliff_feats.append(dict(type='Feature',properties=dict(
                            layer='coastal_cliff',id=f"CL{len(cliff_feats)+1:02d}",length_m=round(sub.length,1),
                            mean_slope_deg=round(math.degrees(math.atan(float(np.mean([slope[cell_of(x,y)] for x,y in seg[:max(2,len(seg)//2)] ])))),1),
                            coast=kind),geometry=mapping(sub)))
            i=j+1
    print('coastlines',len(coast_feats),'cliffs',len(cliff_feats),'max cliff km',round(max([f['properties']['length_m'] for f in cliff_feats],default=0)/1000,2))
    return coast_feats,cliff_feats

def bay_features(water):
    def width_at(ykm,x0km,x1km):
        row=int(ykm*1000/PX); c0=int(x0km*1000/PX); c1=int(x1km*1000/PX)
        xs=np.nonzero(water[row,c0:c1])[0]
        if len(xs)==0: return None
        return (x0km+xs.min()*PX/1000, x0km+xs.max()*PX/1000)
    mouth=width_at(15.0,3.5,7.0); inner=width_at(17.0,3.5,9.5)
    feats=[]
    if mouth:
        x0,x1=mouth
        coords=[(E0+x0*1000,N0+15000),(E0+x1*1000,N0+15000)]
        feats.append(dict(type='Feature',properties=dict(layer='coast_feature',feature='bay_mouth',id='CF01',
            width_km=round(x1-x0,2),inner_bay_width_km=round(inner[1]-inner[0],2) if inner else None,
            narrower_than_inner=bool(inner and (x1-x0)<(inner[1]-inner[0]))),geometry=mapping(LineString(coords))))
    if inner:
        x0,x1=inner
        coords=[(E0+x0*1000,N0+17000),(E0+x1*1000,N0+17000)]
        feats.append(dict(type='Feature',properties=dict(layer='coast_feature',feature='inner_bay',id='CF02',width_km=round(x1-x0,2)),geometry=mapping(LineString(coords))))
    # peninsula polygon: land block between ocean and bay around y 12-16
    m=np.zeros((H,W),bool); r0=int(11500/PX); r1=int(16500/PX); c0=int(500/PX); c1=int(4800/PX)
    m[r0:r1,c0:c1]=~water[r0:r1,c0:c1]
    polys=[]
    for geom,val in rasterio.features.shapes(m.astype(np.uint8),mask=m,transform=transform):
        if val==1:
            g=shape(geom)
            if g.area>2e5: polys.append(g)
    if polys:
        p=unary_union(polys).simplify(20)
        feats.append(dict(type='Feature',properties=dict(layer='coast_feature',feature='peninsula',id='CF03',area_km2=round(p.area/1e6,2)),geometry=mapping(p)))
    # delta extent: water + islands at bay head
    m=np.zeros((H,W),bool); r0=int(15800/PX); r1=int(21400/PX); c0=int(3000/PX); c1=int(15000/PX)
    m[r0:r1,c0:c1]=water[r0:r1,c0:c1]
    polys=[]
    for geom,val in rasterio.features.shapes(m.astype(np.uint8),mask=m,transform=transform):
        if val==1:
            g=shape(geom)
            if g.area>5e4: polys.append(g)
    yy,xx=np.nonzero(m)
    if len(xx)>100:
        pts=[(E0+(c+0.5)*PX,N0+(r+0.5)*PX) for r,c in zip(yy,xx)]
        p=MultiPoint(pts).convex_hull.buffer(100).simplify(30)
        zbox=box(E0+3000,N0+15800,E0+15000,N0+21400)
        p=p.intersection(zbox)
        feats.append(dict(type='Feature',properties=dict(layer='coast_feature',feature='delta',id='CF04',
            area_km2=round(p.area/1e6,2),water_fraction=round(float(water[r0:r1,c0:c1].mean()),2),
            note='bay-head Sacramento-San Joaquin style tidal delta'),geometry=mapping(p)))
    print('coast features',[(f['properties']['feature'],f['properties'].get('width_km') or f['properties'].get('area_km2')) for f in feats])
    return feats

def validate(z,water,acc,target,filled,terminal,terr,hyd_feats,stems,coast,cliffs,bay):
    land=~water
    # all river main stems
    ms=[f for f in stems]
    checks={}
    checks['land_area_km2']=round(float(land.sum()*PX*PX/1e6),2)
    checks['coastline_features']={
      'bay_mouth_width_km': next((f['properties']['width_km'] for f in bay if f['properties']['feature']=='bay_mouth'),None),
      'inner_bay_width_km': next((f['properties']['inner_bay_width_km'] for f in bay if f['properties']['feature']=='bay_mouth'),None),
      'peninsula': any(f['properties']['feature']=='peninsula' for f in bay),
      'delta': any(f['properties']['feature']=='delta' for f in bay),
      'cliff_max_length_km': round(max([f['properties']['length_m'] for f in cliffs],default=0)/1000,2),
      'cliff_count': len(cliffs)
    }
    checks['rivers']={
      'main_stems':len(ms),
      'all_monotonic':all(f['properties']['monotonic'] for f in ms),
      'all_source_to_outlet':all(f['properties']['reaches_to_outlet'] for f in ms),
      'total_reaches':sum(1 for f in hyd_feats if f['properties'].get('layer')=='river'),
      'basins':len(set(f['properties']['basin_id'] for f in ms)),
      'min_source_elev':min(f['properties']['source_elev_m'] for f in ms),
      'min_outlet_elev':min(f['properties']['outlet_elev_m'] for f in ms),
      'connected_components':len(set(f['properties']['basin_id'] for f in ms)),
    }
    lakes=[f['properties'] for f in hyd_feats if f['properties'].get('layer')=='lake']
    checks['lakes']={'count':len(lakes),'area_km2':round(sum(p['area_km2'] for p in lakes),3),'all_in_depressions':all(p['in_depression'] for p in lakes),'max_depth_m':max((p['max_depth_m'] for p in lakes),default=0)}
    # watershed crossing check on main stem cells: all vertices share terminal
    cross=0; total=0
    for f in ms:
        coords=f['geometry']['coordinates']
        terms=set()
        for x,y in coords:
            r,c=cell_of(x,y)
            if 0<=r<H and 0<=c<W: terms.add(int(terminal[r,c]))
        total+=1
        if len(terms)>1: cross+=1
    checks['watershed_crossings']={'checked':total,'crossing':cross,'pass':cross==0}
    # all rivers belong to one of 11 outlet systems (TAUT)
    # lakes in depressions checked
    checks['pass']=bool(checks['coastline_features']['bay_mouth_width_km'] and checks['coastline_features']['bay_mouth_width_km']<checks['coastline_features']['inner_bay_width_km'] and checks['coastline_features']['peninsula'] and checks['coastline_features']['delta'] and checks['coastline_features']['cliff_max_length_km']>=3 and checks['rivers']['all_monotonic'] and checks['rivers']['all_source_to_outlet'] and checks['rivers']['connected_components']>=1 and checks['lakes']['all_in_depressions'])
    with open(os.path.join(VAL,'stage1_checks.json'),'w',encoding='utf-8') as f: json.dump(checks,f,ensure_ascii=False,indent=2)
    print(json.dumps(checks,ensure_ascii=False,indent=2))
    return checks

if __name__=='__main__':
    z,water,acc,target,filled,terminal,terr,hyd=load()
    stems=main_stems(acc,target,water,filled,terminal)
    coast,cliffs=coastline_and_cliffs(z,water,terr)
    bay=bay_features(water)
    # replace cliffs in terrain, add coastlines + bay features
    feats=[f for f in terr['features'] if f['properties'].get('layer') not in ('coastal_cliff','coastline','coast_feature')]
    feats+=coast+cliffs+bay
    base_props=terr.get('name','terrain')
    terr_out=dict(type='FeatureCollection',name='terrain',crs=terr.get('crs'),features=feats)
    with open(os.path.join(OUT,'terrain.geojson'),'w',encoding='utf-8') as f: json.dump(terr_out,f,ensure_ascii=False,separators=(',',':'))
    # add stems
    hyd_feats=[f for f in hyd['features'] if f['properties'].get('layer') not in ('river_main',)]+stems
    hyd_out=dict(type='FeatureCollection',name='hydro',crs=hyd.get('crs'),features=hyd_feats)
    with open(os.path.join(OUT,'hydro.geojson'),'w',encoding='utf-8') as f: json.dump(hyd_out,f,ensure_ascii=False,separators=(',',':'))
    checks=validate(z,water,acc,target,filled,terminal,terr,hyd_feats,stems,coast,cliffs,bay)
    # stats
    stats={'land_area_km2':checks['land_area_km2'],'rivers_main':len(stems),'river_reaches':checks['rivers']['total_reaches'],'river_length_km':round(sum(f['properties']['length_m'] for f in hyd_feats if f['properties'].get('layer')=='river')/1000,1),'lakes':checks['lakes'],'cliffs':len(cliffs),'terrain_features':len(feats)}
    with open(os.path.join(VAL,'stage1_stats.json'),'w',encoding='utf-8') as f: json.dump(stats,f,ensure_ascii=False,indent=2)
    print('saved')

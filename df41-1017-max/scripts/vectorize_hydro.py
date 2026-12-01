
# -*- coding: utf-8 -*-
"""Stage 1: vectorize hydrology and terrain; write terrain.geojson + hydro.geojson."""
import numpy as np, os, json, math, sys
from collections import Counter, deque
from scipy.ndimage import label, gaussian_filter
from shapely.geometry import LineString, Polygon, MultiLineString, shape, mapping, Point
from shapely.ops import unary_union
import rasterio.features
from rasterio.transform import Affine
sys.path.insert(0, r'D:\SAHD-Bench\df41\scripts')
from lib_terrain import PX,W,H,E0,N0,INTERIM

OUT=os.path.join(r'D:\SAHD-Bench\df41','01_terrain'); os.makedirs(OUT,exist_ok=True)
VAL=os.path.join(r'D:\SAHD-Bench\df41','validation'); os.makedirs(VAL,exist_ok=True)
BANDS=[(0,30),(30,80),(80,150),(150,250),(250,400),(400,600),(600,850),(850,1150),(1150,1500),(1500,2200)]
BAND_COLORS=['#dfe8dc','#d6e2d1','#c9d9c4','#bfd0b2','#c8cba8','#d4c89e','#d9bd94','#d8b08b','#cda18a','#c8b0a6','#e3dedb']

def xy(r,c):
    return (E0 + (c+0.5)*PX, N0 + (r+0.5)*PX)

def load():
    z=np.load(os.path.join(INTERIM,'terrain_smooth.npy')).astype(np.float64)
    water=np.load(os.path.join(INTERIM,'water_smooth.npy')).astype(bool)
    filled=np.load(os.path.join(INTERIM,'filled_smooth.npy')).astype(np.float64)
    acc=np.load(os.path.join(INTERIM,'acc_smooth.npy'))
    target=np.load(os.path.join(INTERIM,'target_smooth.npy'))
    dirs=np.load(os.path.join(INTERIM,'dir_smooth.npy'))
    # terminal outlet for every land cell
    H,W=z.shape; flat_t=target.ravel(); flat_land=(~water).ravel(); flat_w=water.ravel()
    term=np.full(H*W,-1,np.int64)
    for start in np.nonzero(flat_land)[0]:
        if term[start]!=-1: continue
        path=[]; cur=int(start)
        while True:
            if term[cur]!=-1:
                t=term[cur]; break
            b=flat_t[cur]
            if b<0 or b==-2 or flat_w[b]:
                t=cur; term[cur]=cur; break
            path.append(cur); cur=int(b)
        for q in path: term[q]=t
    terminal=term.reshape(H,W)
    np.save(os.path.join(INTERIM,'terminal_smooth.npy'),terminal)
    return z,water,filled,acc,target,dirs,terminal

def basin_select(terminal, acc, water):
    land=~water
    cnt=Counter(terminal[land].ravel().tolist())
    # keep top systems by area >= 5 km2 -> >=32000 cells
    keep=set(int(t) for t,n in cnt.items() if n*PX*PX/1e6>=5.0)
    print('basins >=5km2',len(keep))
    return keep, cnt

def reach_vectorize(acc, target, terminal, keep, th=1000):
    land=np.load(os.path.join(INTERIM,'water_design.npy')).astype(bool)==False
    net=(acc>=th)&land
    # only cells draining to selected terminal
    term=terminal
    term_of_cell=np.where(land,terminal,-1)
    net &= np.isin(term_of_cell, list(keep))
    ys,xs=np.nonzero(net)
    cells=set(zip(ys.tolist(),xs.tolist()))
    def neigh():
        pass
    # build downstream (cell or None for water outlet)
    down={}
    for y,x in cells:
        b=int(target[y,x])
        if b<0:
            down[(y,x)]=None
        else:
            r,c=divmod(b,W)
            down[(y,x)]=(r,c) if (r,c) in cells else None
    upcnt=Counter()
    for k,v in down.items():
        if v is not None: upcnt[v]+=1
    nodes=[]
    for k in cells:
        u=upcnt.get(k,0); d=down[k]
        if u!=1 or d is None or upcnt.get(d,0)>1:
            nodes.append(k)
    nodes=set(nodes)
    # trace reaches from each node that has downstream, or source nodes
    reaches=[]; used=set()
    # reach starts at every node; if node has upstream 0 and downstream, start; if confluence also start
    for s in nodes:
        # start only if source or confluence (upcnt !=1) ; skip if it's a mid-chain? nodes includes upstream; start from all nodes
        cur=s
        # avoid tracing from node whose only role is end? We trace downward from all nodes that are sources/confluences
        if upcnt.get(s,0)==1 and s not in nodes:
            continue
        pts=[cur]
        while True:
            d=down.get(cur)
            if d is None: break
            if d in nodes:
                pts.append(d); break
            if d in pts: break
            pts.append(d); cur=d
            if len(pts)>20000: break
        if len(pts)>=2:
            key=(pts[0],pts[-1],len(pts))
            if key in used: continue
            used.add(key); reaches.append(pts)
    # remove reaches that are subsegments of others? keep all unique.
    print('reaches raw',len(reaches))
    return net,reaches,down,upcnt

def smooth_line(coords):
    # Chaikin 2x, then simplify
    for _ in range(2):
        new=[coords[0]]
        for i in range(len(coords)-1):
            p,q=coords[i],coords[i+1]
            new.append((0.75*p[0]+0.25*q[0],0.75*p[1]+0.25*q[1]))
            new.append((0.25*p[0]+0.75*q[0],0.25*p[1]+0.75*q[1]))
        new.append(coords[-1]); coords=new
    ls=LineString(coords)
    return ls.simplify(12.5,preserve_topology=True)

def build_rivers(z,acc,water,filled,target,terminal,dirs):
    keep,cnt=basin_select(terminal,acc,water)
    net,reaches,down,upcnt=reach_vectorize(acc,target,terminal,keep,th=1000)
    feats=[]
    # sort by length desc
    data=[]
    for pts in reaches:
        coords=[xy(r,c) for r,c in pts]
        ls=smooth_line(coords)
        if ls.length<150: continue
        zs=[float(filled[r,c]) for r,c in pts]
        # source = first, mouth = last
        src=pts[0]; mouth=pts[-1]
        data.append(dict(pts=pts,ls=ls,zs=zs,src=src,mouth=mouth))
    # Strahler order
    # assign ids
    for i,d in enumerate(sorted(data,key=lambda d:-d['ls'].length)):
        d['id']=f"R{i+1:03d}"
    # compute order via simple: order = 1 + max(upstream orders) if >=2 same; use network reach graph
    # Build reach upstream map by matching reach end points to starts
    starts={}
    for d in data: starts.setdefault(d['src'],[]).append(d)
    ends={}
    for d in data: ends.setdefault(d['mouth'],[]).append(d)
    # determine upstream reaches: reach starts at node; upstream reach ends at same node
    up={id(d):[] for d in data}
    for d in data:
        for u in ends.get(d['src'],[]):
            if u is not d: up[id(d)].append(u)
    order={}
    def calc(d,stack=()):
        if id(d) in order: return order[id(d)]
        if id(d) in stack: return 1
        ups=up[id(d)]
        if not ups: o=1
        else:
            os_=[calc(u,stack+(id(d),)) for u in ups]
            o=max(os_) if os_.count(max(os_))==1 else max(os_)+1
        order[id(d)]=o; return o
    for d in data: calc(d)
    # outlet basin area
    for i,d in enumerate(sorted(data,key=lambda d:-d['ls'].length)):
        term=int(terminal[d['mouth']])
        area=cnt.get(term,0)*PX*PX/1e6
        zs=d['zs']
        # force non-increasing (filled surface should be; report violations)
        mono=all(zs[j]>=zs[j+1]-0.02 for j in range(len(zs)-1))
        feats.append(dict(
            type='Feature',
            properties=dict(layer='river',id=d['id'],name=f"River {i+1:02d}",order=int(order[id(d)]),
                length_m=round(d['ls'].length,1),source_elev_m=round(zs[0],1),mouth_elev_m=round(zs[-1],1),
                mean_gradient=round((zs[0]-zs[-1])/max(d['ls'].length,1),5),basin_id=f"B{abs(term)%1000:03d}",
                basin_area_km2=round(area,2),monotonic=mono,source_xy=[round(xy(*d['src'])[0],1),round(xy(*d['src'])[1],1)],mouth_xy=[round(xy(*d['mouth'])[0],1),round(xy(*d['mouth'])[1],1)]),
            geometry=mapping(d['ls'])
        ))
    print('river features',len(feats))
    return feats,keep

def polygonize_mask(mask, transform=None, simplify=20):
    if transform is None:
        transform=Affine(PX,0,E0,0,PX,N0)
    feats=[]
    for geom,val in rasterio.features.shapes(mask.astype(np.uint8), mask=mask, transform=transform):
        if val!=1: continue
        g=shape(geom)
        g=g.simplify(simplify,preserve_topology=True)
        if not g.is_empty and g.area>1000:
            feats.append(g)
    return feats

def build_lakes(z,water,filled):
    land=~water
    depth=np.maximum(filled-z,0)
    m=(depth>2.0)&land
    lab,n=label(m)
    sizes=np.bincount(lab.ravel()); sizes[0]=0
    order=np.argsort(sizes)[::-1]
    out=[]; k=0
    for li in order:
        if sizes[li]*PX*PX/1e6 < 0.05: break
        k+=1
        if k>12: break
        mask=(lab==li)
        polys=polygonize_mask(mask,simplify=15)
        if not polys: continue
        mp=unary_union(polys)
        zs=z[mask]
        out.append(dict(type='Feature',properties=dict(layer='lake',id=f"L{k:02d}",name=f"Lake {k:02d}",
            area_km2=round(sizes[li]*PX*PX/1e6,3),surface_elev_m=round(float(np.median(filled[mask])),1),
            max_depth_m=round(float(depth[mask].max()),1),in_depression=True),geometry=mapping(mp)))
    print('lakes',len(out))
    return out

def build_terrain(z,water):
    land=~water
    feats=[]
    # land
    land_polys=polygonize_mask(land,simplify=15)
    for i,p in enumerate(land_polys):
        feats.append(dict(type='Feature',properties=dict(layer='land',id=f"LAND{i+1:02d}",area_km2=round(p.area/1e6,2)),geometry=mapping(p)))
    # water
    water_polys=polygonize_mask(water,simplify=15)
    for i,p in enumerate(water_polys):
        feats.append(dict(type='Feature',properties=dict(layer='water',id=f"WAT{i+1:02d}",area_km2=round(p.area/1e6,2)),geometry=mapping(p)))
    # elevation bands
    n=len(BANDS)
    cls=np.zeros((H,W),np.uint8)
    for i,(lo,hi) in enumerate(BANDS):
        cls[(z>=lo)&(z<hi)&land]=i+1
    cls[(z>=BANDS[-1][1])&land]=n
    for i,(lo,hi) in enumerate(BANDS+[(BANDS[-1][1],2000)]):
        mask=cls==(i+1)
        if not mask.any(): continue
        polys=polygonize_mask(mask,simplify=25)
        for p in polys:
            feats.append(dict(type='Feature',properties=dict(layer='elevation_band',band=i+1,
                elev_min_m=lo,elev_max_m=hi,fill=BAND_COLORS[min(i,len(BAND_COLORS)-1)]),geometry=mapping(p)))
    # peaks: local maxima using max filter
    from scipy.ndimage import maximum_filter
    mx=maximum_filter(z,size=25)
    pm=(z==mx)&land&(z>150)
    lab,nn=label(pm)
    peaks=[]
    for li in range(1,nn+1):
        yy,xx=np.nonzero(lab==li)
        # prominence proxy: z - median 500m ring
        r,c=int(yy[0]),int(xx[0]); peaks.append((float(z[r,c]),r,c))
    peaks=sorted(peaks,reverse=True)[:8]
    for i,(zv,r,c) in enumerate(peaks):
        x,y=xy(r,c)
        feats.append(dict(type='Feature',properties=dict(layer='peak',id=f"PK{i+1:02d}",name=f"Peak {i+1:02d}",elev_m=round(zv,1)),geometry=mapping(Point(x,y))))
    # cliff segments: land near water with high slope
    gy,gx=np.gradient(z,PX,PX)
    slope=np.hypot(gx,gy)
    near=land.copy()
    from scipy.ndimage import binary_dilation
    near_water=binary_dilation(water,iterations=3)&land
    cliff=(near_water)&(slope>0.55)
    # group boundary cells; output as points merged into lines by connected components (skeleton-ish)
    labc,nc=label(cliff)
    cliff_feats=[]
    for li in range(1,nc+1):
        yy,xx=np.nonzero(labc==li)
        if len(yy)<20: continue
        pts=[xy(int(r),int(c)) for r,c in zip(yy,xx)]
        # sort along boundary by angle around centroid (rough)
        cx=sum(p[0] for p in pts)/len(pts); cy=sum(p[1] for p in pts)/len(pts)
        pts.sort(key=lambda p:math.atan2(p[1]-cy,p[0]-cx))
        # split if huge jumps
        ls=LineString(pts).simplify(25)
        if ls.length>=3000:
            cliff_feats.append(dict(type='Feature',properties=dict(layer='coastal_cliff',id=f"CL{len(cliff_feats)+1:02d}",
                length_m=round(ls.length,1),mean_slope_deg=round(math.degrees(math.atan(float(slope[labc==li].mean()))),1),
                coast='west'),geometry=mapping(ls)))
    feats+=cliff_feats
    print('terrain features',len(feats),'cliffs',len(cliff_feats))
    return feats

if __name__=='__main__':
    z,water,filled,acc,target,dirs,terminal=load()
    rivers,keep=build_rivers(z,acc,water,filled,target,terminal,dirs)
    lakes=build_lakes(z,water,filled)
    terrain=build_terrain(z,water)
    # save
    def save(fc,path):
        with open(path,'w',encoding='utf-8') as f: json.dump(fc,f,ensure_ascii=False,separators=(',',':'))
        print('wrote',path,os.path.getsize(path)/1e6,'MB')
    save(dict(type='FeatureCollection',name='terrain',crs=dict(type='name',properties=dict(name='urn:ogc:def:crs:EPSG::3310')),features=terrain),os.path.join(OUT,'terrain.geojson'))
    save(dict(type='FeatureCollection',name='hydro',crs=dict(type='name',properties=dict(name='urn:ogc:def:crs:EPSG::3310')),features=rivers+lakes),os.path.join(OUT,'hydro.geojson'))
    # stats
    rstats=[f['properties'] for f in rivers]
    lstats=[f['properties'] for f in lakes]
    tstats=[f['properties'] for f in terrain]
    stats=dict(land_area_km2=round(float((~water).sum()*PX*PX/1e6),2),water_area_km2=round(float(water.sum()*PX*PX/1e6),2),
        rivers=len(rivers),river_length_km=round(sum(p['length_m'] for p in rstats)/1000,2),basins=len(set(p['basin_id'] for p in rstats)),
        lakes=len(lakes),lake_area_km2=round(sum(p['area_km2'] for p in lstats),3),cliffs=sum(1 for p in tstats if p['layer']=='coastal_cliff'),
        peaks=sum(1 for p in tstats if p['layer']=='peak'),monotonic_all=all(p['monotonic'] for p in rstats),
        band_features=sum(1 for p in tstats if p['layer']=='elevation_band'))
    with open(os.path.join(VAL,'stage1_stats.json'),'w',encoding='utf-8') as f: json.dump(stats,f,ensure_ascii=False,indent=2)
    print(json.dumps(stats,ensure_ascii=False,indent=2))

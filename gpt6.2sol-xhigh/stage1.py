"""Stage 1: deterministic DEM splice and hydrological conditioning, EPSG:3310.
Run with Python 3, numpy, scipy, requests, pyproj, rasterio, shapely.
"""
import concurrent.futures as cf
import hashlib, json, math, pathlib, sys, time
from collections import defaultdict
import numpy as np
import requests
from pyproj import Transformer
from scipy import ndimage as nd
import rasterio
from rasterio.features import shapes
from rasterio.io import MemoryFile
from rasterio.transform import from_origin
from shapely import make_valid
from shapely.geometry import Point, mapping, shape
from shapely.ops import unary_union
from scipy.spatial.distance import pdist

X0,Y0,W,H = -280000,-130000,16800,12800
D=16   # Four design pixels per operative elevation sample.
NR,NC=H//D,W//D
TX=from_origin(X0,Y0+H,D,D)
CRS={"type":"name","properties":{"name":"EPSG:3310"}}
TO_ALB=Transformer.from_crs(4326,3310,always_xy=True)
TO_WM=Transformer.from_crs(3310,3857,always_xy=True)
WORLD=20037508.342789244
ZOOM=12
N=2**ZOOM
TILE=512
M=2*WORLD/(TILE*N)
CACHE=pathlib.Path('dem-source-cache')
BASE='https://elevation-tiles-prod.s3.amazonaws.com/geotiff'
PATCH={ # donor anchor lon,lat, design local x,y, horizontal scale and rotation CCW, vertical scale, donor base, output base, radius
 'bay':(-122.419,37.775,4660,8410,.245,14,.55,0,0,5200),
 'basin':(-118.244,34.052,10260,4850,.130,5,.30,0,0,6300),
 'desert':(-115.173,36.116,12200,9340,.216,-8,.37,570,84,4450),
 'sierra':(-119.470,37.880,7930,7870,.202,-19,.35,1180,145,4650),
 'range':(-121.632,36.241,4550,3970,.213,22,.46,0,55,4500),
 'delta':(-121.846,38.035,14850,5250,.231,174,.47,0,7,2850),
}


def source_to_design(k,e,n):
    lon,lat,a,b,s,t,*_=PATCH[k]
    e0,n0=TO_ALB.transform(lon,lat)
    t=math.radians(t); c,q=math.cos(t),math.sin(t)
    return X0+a+s*(c*(e-e0)-q*(n-n0)),Y0+b+s*(q*(e-e0)+c*(n-n0))


def design_to_source(k,x,y):
    lon,lat,a,b,s,t,*_=PATCH[k]
    e0,n0=TO_ALB.transform(lon,lat)
    t=math.radians(t); c,q=math.cos(t),math.sin(t)
    return e0+(c*(x-a)+q*(y-b))/s,n0+(-q*(x-a)+c*(y-b))/s


def get_tile(tile):
    a,b=tile; url=f'{BASE}/{ZOOM}/{a}/{b}.tif'
    path=CACHE/f'{ZOOM}-{a}-{b}.tif'; meta=path.with_suffix('.json')
    if not path.exists() or not meta.exists():
        for att in range(3):
            try:
                res=requests.get(url,timeout=(12,28)); res.raise_for_status()
                data=res.content
                info={"url":url,"upstream_coverage":res.headers.get('x-amz-meta-x-imagery-sources'),"etag":res.headers.get('ETag'),"sha256":hashlib.sha256(data).hexdigest()}
                path.write_bytes(data); meta.write_text(json.dumps(info),encoding='utf8'); break
            except requests.RequestException:
                if att==2: raise
                time.sleep(1+att)
    return path, json.loads(meta.read_text(encoding='utf8'))


def smooth(lo,hi,z):
    p=np.clip((z-lo)/(hi-lo),0,1); return p*p*(3-2*p)


def mosaic():
    CACHE.mkdir(exist_ok=True)
    xx,yy=np.meshgrid((np.arange(NC)+.5)*D,H-(np.arange(NR)+.5)*D)
    plans={}; tiles=set()
    for k, (_,_,a,b,_,_,vs,vb,vo,radius) in PATCH.items():
        dist=np.hypot(xx-a,yy-b)
        i,j=np.where(dist<radius)
        ee,nn=design_to_source(k,xx[i,j],yy[i,j]); wm_x,wm_y=TO_WM.transform(ee,nn)
        cx=(wm_x+WORLD)/M-.5; cy=(WORLD-wm_y)/M-.5
        a0,b0,a1,b1=int(cx.min())//TILE,int(cy.min())//TILE,(int(cx.max())+1)//TILE,(int(cy.max())+1)//TILE
        ts={(u,v) for u in range(a0,a1+1) for v in range(b0,b1+1)}
        tiles |= ts; plans[k]=(i,j,cx,cy,a0,b0,a1,b1,ts,dist[i,j],vs,vb,vo,radius)
    with cf.ThreadPoolExecutor(max_workers=16) as ex:
        paths=dict(zip(sorted(tiles),ex.map(get_tile,sorted(tiles))))
    dems={}
    for k,(i,j,cx,cy,a0,b0,a1,b1,ts,dist,vs,vb,vo,radius) in plans.items():
        raw=np.zeros(((b1-b0+1)*TILE,(a1-a0+1)*TILE),np.float32)
        for u,v in ts:
            with rasterio.open(paths[u,v][0]) as src:
                assert src.crs.to_epsg()==3857 and src.shape==(TILE,TILE)
                raw[(v-b0)*TILE:(v-b0+1)*TILE,(u-a0)*TILE:(u-a0+1)*TILE]=src.read(1)
        val=nd.map_coordinates(raw,[cy-b0*TILE,cx-a0*TILE],order=1,mode='nearest',prefilter=False)
        z=np.full((NR,NC),np.nan,np.float32); z[i,j]=val
        wt=np.zeros((NR,NC),np.float32); wt[i,j]=1-smooth(radius*.52,radius,dist)
        dems[k]=(z,wt,vs,vb,vo)
    num=np.zeros((NR,NC),np.float32); den=num.copy()
    for k,(z,wt,vs,vb,vo) in dems.items():
        weight=wt**2*(.65 if k=='sierra' else .55 if k=='delta' else 1.)
        num+=np.nan_to_num((z-vb)*vs+vo)*weight
        den+=weight
    # Impose the outer island footprint, then cut real marine inlets into it,
    # not into a hand-drawn coastline or hand-drawn contour layer.
    a,b,rx,ry,p=8240,6200,8010,5230,2.55
    env=(1-((np.abs((xx-a)/rx)**p+np.abs((yy-b)/ry)**p)**(1/p)))*min(rx,ry)
    score=env+np.clip((num/np.maximum(.000001,den)-72)*.85,-85,155)
    dist_bay=np.hypot(xx-PATCH['bay'][2],yy-PATCH['bay'][3]); z=dems['bay'][0]
    bay_control=1-smooth(2850,4490,dist_bay)
    west_open=1-smooth(2400,3600,xx)
    bay_control=np.maximum(bay_control,west_open*(1-smooth(2650,4000,np.abs(yy-8750)))*.88)
    score=np.minimum(score,np.where(np.isfinite(z),(z-.23)*40+(1-bay_control)*4700,1e5))
    z=dems['basin'][0]; basin_control=(1-smooth(4030,5560,np.hypot(xx-10500,yy-3200)))*(1-smooth(2500,4550,yy))
    score=np.minimum(score,np.where(np.isfinite(z),(z-.3)*28+(1-basin_control)*4000,1e5))
    z=dems['delta'][0]; area_control=1-smooth(1450,2470,np.hypot(xx-14930,yy-5250))
    score=np.minimum(score,np.where(np.isfinite(z),(z+.02)*82+(1-area_control)*2800,1e5))
    candidate=score>0
    # Any land candidates severed from the main island above 0.04 km² survive as islets.
    comp,t=nd.label(candidate); sz=np.bincount(comp.ravel()); sz[0]=0
    alive=(sz*D*D>=40000); land=alive[comp]; main=comp==sz.argmax()
    # High connected terrain outside ocean; leave closed negative/depressed cells
    # intact, so that the priority flood can measure their sill heights.
    water_lbl,_=nd.label(~land,np.ones((3,3),np.uint8)); ocean=water_lbl==water_lbl[0,0]
    fill_small=(~land)&(~ocean)&(np.bincount(water_lbl.ravel())[water_lbl]<80)
    land|=fill_small
    inside=(~ocean)&(~land)
    dz=np.maximum(.12,num/np.maximum(den,.000001))
    dz=np.where(den>.000001,dz, 2.)
    dz*=.20+.80*smooth(15,640,env)
    zz=np.where(land,np.minimum(dz,np.maximum(3,1.42*nd.distance_transform_edt(land)*D)),np.where(inside,.05,-2.)).astype(np.float32)
    return zz,land,ocean,main,dems,dict((k,paths[k][1]) for k in sorted(paths)),score


def save_grid(name,z,typ,dtype_nodata):
    with rasterio.open(name,'w',driver='GTiff',crs='EPSG:3310',transform=TX,width=NC,height=NR,count=1,dtype=typ,nodata=dtype_nodata,compress='deflate',predictor=2) as f:
        f.write(z.astype(typ),1)
        f.update_tags(analysis_resolution_m=D,reference_resolution_m=4)


def feature(geom,kind,**attrs):
    return {'type':'Feature','geometry':mapping(geom),'properties':{'layer':kind,**attrs}}


def js(path,obj):
    pathlib.Path(path).write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':'),allow_nan=False)+chr(10),encoding='utf8')


def geo(path,fs):
    js(path,{'type':'FeatureCollection','name':path.split('.')[0],'crs':CRS,'features':fs})


def polygons(mask):
    def parts(g):
        if g.geom_type=='Polygon': return [g]
        if hasattr(g,'geoms'): return [j for k in g.geoms for j in parts(k)]
        return []
    vals=mask.astype(np.uint8)
    return [p for g,v in shapes(vals,mask=mask,connectivity=4,transform=TX) if v for p in parts(make_valid(shape(g))) if p.area>0]


def cover_summary(land):
    gs=polygons(land)
    p=max(gs,key=lambda g:g.area)
    peak=pdist(np.asarray(p.convex_hull.exterior.coords)[:-1]).max()/1000
    print('land',sum(q.area for q in gs)/1e6,'largest chord',peak,'parts',len(gs),flush=True)
    for j in range(0,NR,20):
        print(''.join('█' if land[j,i] else ' ' for i in range(0,NC,12)))
    return gs,peak


def prep():
    z,land,ocean,main,dems,tiles,score=mosaic()
    cover_summary(land)
    # Intermediate numerical audit, not a final terrain or drawing.
    np.savez_compressed('stage1-mosaic.npz',z=z,land=land,ocean=ocean,main=main,score=score,bay=dems['bay'][0],basin=dems['basin'][0],delta=dems['delta'][0]);
    js('stage1-provenance.json',{'upstream':'https://registry.opendata.aws/terrain-tiles/','tile_zoom':ZOOM,'source_grids':list(tiles.values()),'epsg':3310,'analysis_m':D,'design_m':4,'patch_parameters':PATCH})


if __name__=='__main__':
    prep()

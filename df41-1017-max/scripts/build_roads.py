
# -*- coding: utf-8 -*-
"""Stage 2a: parse TIGER/Line 1992 roads, density-sparsify, transform into the island."""
import numpy as np, os, sys, math, json, re, hashlib, time
from collections import Counter, defaultdict
import pandas as pd
from pyproj import Transformer
from shapely.geometry import LineString, MultiLineString, shape, box, mapping
from shapely.ops import unary_union
sys.path.insert(0,r'D:\SAHD-Bench\df41\scripts')
from lib_terrain import PX,E0,N0,TO3310,INTERIM
from compose3 import OVERLAYS
from lib_terrain import PX as _PX,W as _W,H as _H
W=_W; H=_H; PX=_PX
ROOT=r'D:\SAHD-Bench\df41'; TIG=os.path.join(ROOT,'data','raw','tiger1992'); OUT=os.path.join(ROOT,'02_roads'); os.makedirs(OUT,exist_ok=True)
DENS=pd.read_csv(os.path.join(ROOT,'data','raw','historical','derived','studyarea_1990_tract_density.csv'))
DENS['county_int']=DENS['county_fips'].astype(int)
DENS['state_int']=DENS['state_fips'].astype(int)
densmap={}
for _,r in DENS.iterrows():
    densmap[(int(r.state_int),int(r.county_int),int(r.tract))]=float(r.density_per_sqkm)
COUNTY_NAMES={'06075':'San Francisco','06001':'Alameda','06013':'Contra Costa','06081':'San Mateo','06041':'Marin','06085':'Santa Clara','06037':'Los Angeles','06059':'Orange','32003':'Clark'}
REGIONS={
 'sf':dict(patch='sf',counties=['06075','06001','06013','06081','06041','06085']),
 'la':dict(patch='la',counties=['06037','06059']),
 'vegas':dict(patch='vegas',counties=['32003']),
}
# land/envelope geometry
landfc=json.load(open(os.path.join(INTERIM,'land_smooth.geojson'),encoding='utf-8'))
landpoly=unary_union([shape(f['geometry']) for f in landfc['features']])
landbuf=landpoly.buffer(60)
LAND_ARR=np.load(os.path.join(INTERIM,'water_smooth.npy'))==False
envpts=json.load(open(os.path.join(INTERIM,'envelope_smooth.json'),encoding='utf-8'))
from shapely.geometry import Polygon
envpoly=Polygon([(x+E0,y+N0) for x,y in envpts])
highbuf=envpoly.buffer(-20)

from PIL import Image, ImageDraw
_img=Image.new('L',(W,H),0); _d=ImageDraw.Draw(_img)
_d.polygon([(x/PX,y/PX) for x,y in envpts],fill=255)
ENVM=np.asarray(_img)>0
def clip_by_mask(ls, klass):
    # densify and split by allowed raster mask
    import shapely
    length=ls.length
    if length>80000: return []
    n=max(2,int(length/25)+1)
    coords=[ls.interpolate(i*length/(n-1)) for i in range(n)]
    allowed=[]
    for p in coords:
        x=p.x-E0; y=p.y-N0
        c=int(x//PX); r=int(y//PX)
        if not(0<=r<H and 0<=c<W): allowed.append(False); continue
        if klass in ('Interstate','US Highway','State Route'): allowed.append(bool(ENVM[r,c]))
        else: allowed.append(bool(LAND_ARR[r,c]))
    out=[]; start=None
    for i,a in enumerate(allowed+[False]):
        if a and start is None: start=i
        if (not a) and start is not None:
            seg=coords[start:i]
            if len(seg)>=2:
                g=LineString(seg)
                if g.length>=20: out.append(g.simplify(6,preserve_topology=True))
            start=None
    return out


def parse_coord(s):
    s=s.strip()
    if not s: return None
    try:
        v=int(s)
    except: return None
    return v/1e6

def route_info(fedirp,fename,fetype,fedirs):
    s=(' '.join([fedirp,fename,fetype,fedirs])).upper()
    s=re.sub(r'\s+',' ',s).strip()
    m=re.search(r'\bI\s*[-– ]?\s*(\d{1,3})\b',s)
    if m: return f"I-{int(m.group(1))}", 'Interstate'
    m=re.search(r'\bUS\s*(?:HWY|HIGHWAY|ROUTE)?\s*[- ]?\s*(\d{1,3})\b',s)
    if m: return f"US-{int(m.group(1))}", 'US Highway'
    m=re.search(r'\b(?:SR|STATE\s*(?:HWY|HIGHWAY|ROUTE)|CA)\s*[- ]?\s*(\d{1,3})\b',s)
    if m: return f"SR-{int(m.group(1))}", 'State Route'
    return None,None

def class_for(cfcc,route_type,route):
    if cfcc.startswith('A1'):
        if route_type: return route_type
        return 'Interstate'
    if cfcc.startswith('A2'):
        if route_type: return route_type
        return 'County Road'
    if cfcc.startswith('A3'):
        if route_type=='State Route': return 'State Route'
        return 'County Road'
    if cfcc.startswith('A4') or cfcc.startswith('A0'): return 'Local'
    return None

def dens_key(raw):
    if not raw or raw.strip()=='' : return None
    raw=raw.ljust(6)
    try:
        basic=int(raw[:4]); suffix=int(raw[4:6]) if raw[4:6].strip() else 0
    except: return None
    if basic<=0: return None
    return basic if suffix==0 else basic*100+suffix

def get_density(statel,countyl,ctbl,ctbr):
    vals=[]
    for raw in (ctbl,ctbr):
        k=dens_key(raw)
        if k is not None:
            v=densmap.get((int(statel),int(countyl),k))
            if v is not None: vals.append(v)
    if vals: return max(vals)
    return 0.0

def parse_shape_file(path):
    shapes=defaultdict(list)
    with open(path,'r',encoding='latin-1') as f:
        for line in f:
            if line[0]!='2': continue
            try: tlid=int(line[5:15])
            except: continue
            pts=[]
            for i in range(10):
                lo=18+19*i; la=28+19*i
                lon=parse_coord(line[lo:lo+10]); lat=parse_coord(line[la:la+9])
                if lon is None or lat is None: break
                if lon==0.0 and lat==0.0: break   # TIGER zero padding for unused shape-point slots
                if abs(lon)>180 or abs(lat)>90: break
                pts.append((lon,lat))
            if pts: shapes[tlid]=pts
    return shapes

def keep_local(dens,namekey,region):
    if dens>=8000: p=0.52
    elif dens>=4000: p=0.40
    elif dens>=2000: p=0.29
    elif dens>=800: p=0.17
    elif dens>=200: p=0.08
    elif dens>=50: p=0.03
    else: p=0.008
    h=int(hashlib.md5((region+'|'+namekey).encode()).hexdigest()[:8],16)%10000
    return h < p*10000

def line_parts(geom):
    if geom is None or geom.is_empty: return []
    if geom.geom_type=='LineString': return [geom]
    if hasattr(geom,'geoms'):
        out=[]
        for gg in geom.geoms: out+=line_parts(gg)
        return out
    return []

def transform_patch(lonlat_pts,p):
    lonw,lone,lats,latn=p['bbox']
    cs=[(lonw,lats),(lone,lats),(lone,latn),(lonw,latn)]
    xy=np.array([TO3310.transform(lo,la) for lo,la in cs])
    Xc,Yc=xy[:,0].mean(),xy[:,1].mean()
    th=math.radians(p['rot']); s=1/6
    R=np.array([[math.cos(th),-math.sin(th)],[math.sin(th),math.cos(th)]])
    out=[]
    for lo,la in lonlat_pts:
        X,Y=TO3310.transform(lo,la)
        d=R@np.array([X-Xc,Y-Yc])*s
        out.append((p['tx']+d[0]+E0, p['ty']+d[1]+N0))
    return out

def build():
    all_feats=[]; stats=Counter(); kept_len=Counter()
    for region,cfg in REGIONS.items():
        p=OVERLAYS[cfg['patch']]; lonw,lone,lats,latn=p['bbox']
        bbox=box(lonw,lats,lone,latn)
        for cty in cfg['counties']:
            d=os.path.join(TIG,f'{cty}')
            f51=os.path.join(d,f'TGR{cty}.F51'); f52=os.path.join(d,f'TGR{cty}.F52')
            if not os.path.exists(f51): print('missing',f51); continue
            t0=time.time()
            shapes=parse_shape_file(f52) if os.path.exists(f52) else {}
            n=0; kept=0
            with open(f51,'r',encoding='latin-1') as f:
                for line in f:
                    if line[0]!='1': continue
                    n+=1
                    cfcc=line[55:58]
                    if not (cfcc.startswith('A1') or cfcc.startswith('A2') or cfcc.startswith('A3') or cfcc.startswith('A4') or cfcc.startswith('A0')): continue
                    if cfcc.startswith('A6') or cfcc.startswith('A7'): continue
                    try: tlid=int(line[5:15])
                    except: continue
                    lon0=parse_coord(line[190:200]); lat0=parse_coord(line[200:209]); lon1=parse_coord(line[209:219]); lat1=parse_coord(line[219:228])
                    if lon0 is None or lat0 is None or lon1 is None or lat1 is None: continue
                    if not bbox.intersects(LineString([(lon0,lat0),(lon1,lat1)])): continue
                    fedirp=line[17:19].strip(); fename=line[19:49].strip(); fetype=line[49:53].strip(); fedirs=line[53:55].strip()
                    route,route_type=route_info(fedirp,fename,fetype,fedirs)
                    klass=class_for(cfcc,route_type,route)
                    if klass is None: continue
                    statel=line[130:132].strip() or '06'; countyl=line[134:137].strip() or cty[2:]
                    ctbl=line[170:176]; ctbr=line[176:182]
                    dens=get_density(statel,countyl,ctbl,ctbr)
                    # sparsification
                    if klass=='Local':
                        namekey=re.sub(r'\s+',' ',f'{fedirp}|{fename}|{fetype}|{fedirs}').strip().lower() or str(tlid)
                        if not keep_local(dens,namekey,region): continue
                    elif klass=='County Road':
                        if dens<120:
                            h=int(hashlib.md5((region+'|'+fename).encode()).hexdigest()[:8],16)%100
                            if h>=20: continue
                    # geometry in lonlat
                    pts=[(lon0,lat0)]+shapes.get(tlid,[])+[(lon1,lat1)]
                    # dedup consecutive
                    clean=[]
                    for q in pts:
                        if not clean or abs(q[0]-clean[-1][0])>1e-7 or abs(q[1]-clean[-1][1])>1e-7: clean.append(q)
                    if len(clean)<2: continue
                    ls=LineString(clean).intersection(bbox)
                    if ls.is_empty: continue
                    for g in line_parts(ls):
                        if g.length<1e-6: continue
                        # convert to design
                        coords=transform_patch(list(g.coords),p)
                        dls=LineString(coords)
                        for part in clip_by_mask(dls,klass):
                            if part.length<20: continue
                            # grade later; bridge flag if midpoint over water (handled in finalize)
                            feats_props=dict(layer='road',region=region,county=COUNTY_NAMES.get(cty,cty),
                                class_rank={'Interstate':1,'US Highway':2,'State Route':3,'County Road':4,'Local':5}[klass],
                                **{'class':klass},route=route or '',name_1992=re.sub(r'\s+',' ',f'{fedirp} {fename} {fetype} {fedirs}').strip(),
                                cfcc=cfcc,density_1990=round(dens,1),lanes=0,length_m=round(part.length,1),source='TIGER/Line 1992')
                            # lanes inferred
                            if klass=='Interstate': lanes=6 if dens>1500 else 4
                            elif klass=='US Highway': lanes=4 if dens>600 else 2
                            elif klass=='State Route': lanes=4 if dens>3000 else 2
                            elif klass=='County Road': lanes=2
                            else: lanes=2 if dens>=300 else 1
                            feats_props['lanes']=lanes
                            all_feats.append(dict(type='Feature',properties=feats_props,geometry=mapping(part)))
                            kept+=1; kept_len[klass]+=part.length; stats[klass]+=1
            print(region,cty,'chains',n,'kept',kept,'time',round(time.time()-t0,1))
    fc=dict(type='FeatureCollection',name='roads_city',crs=dict(type='name',properties=dict(name='urn:ogc:def:crs:EPSG::3310')),features=all_feats)
    with open(os.path.join(OUT,'roads_city.geojson'),'w',encoding='utf-8') as f: json.dump(fc,f,ensure_ascii=False,separators=(',',':'))
    print('total features',len(all_feats))
    print('by class',stats)
    print('length km',{k:round(v/1000,1) for k,v in kept_len.items()})
    with open(os.path.join(OUT,'roads_city_stats.json'),'w',encoding='utf-8') as f: json.dump({'features':len(all_feats),'by_class':stats,'length_km':{k:round(v/1000,1) for k,v in kept_len.items()}},f,indent=2)
if __name__=='__main__': build()

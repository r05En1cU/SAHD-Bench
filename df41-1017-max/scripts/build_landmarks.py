
# -*- coding: utf-8 -*-
"""Stage 4: landmark candidate and decision tables + map point layer."""
import pandas as pd, numpy as np, os, sys, math, json, json
from pyproj import Transformer
from scipy.ndimage import distance_transform_edt
from shapely.geometry import Point, mapping
sys.path.insert(0,r'D:\SAHD-Bench\df41\scripts')
from lib_terrain import PX,W,H,E0,N0,TO3310,INTERIM
from compose3 import OVERLAYS
ROOT=r'D:\SAHD-Bench\df41'; OUT=os.path.join(ROOT,'04_landmarks'); os.makedirs(OUT,exist_ok=True)
raw=pd.read_csv(os.path.join(ROOT,'research','landmarks','candidates_raw.csv'))
land=~np.load(os.path.join(INTERIM,'water_smooth.npy')).astype(bool)
dist,ind=distance_transform_edt(~land,return_distances=True,return_indices=True)

def snap_land(x,y):
    c=int(x/PX); r=int((H-1)-y/PX)  # not used; design y increases with row
    # arrays stored row0=y0
    r=int(y/PX); c=int(x/PX)
    r=max(0,min(H-1,r)); c=max(0,min(W-1,c))
    if land[r,c]: return x,y,0.0
    rr,cc=ind[0,r,c],ind[1,r,c]
    d=math.hypot((cc-c)*PX,(rr-r)*PX)
    return (cc+0.5)*PX,(rr+0.5)*PX,d

def patch_xy(lat,lon,pname):
    p=OVERLAYS[pname]; lonw,lone,lats,latn=p['bbox']
    if not(lonw-1e-6<=lon<=lone+1e-6 and lats-1e-6<=lat<=latn+1e-6): return None
    cs=[(lonw,lats),(lone,lats),(lone,latn),(lonw,latn)]
    xy=np.array([TO3310.transform(lo,la) for lo,la in cs]); Xc,Yc=xy[:,0].mean(),xy[:,1].mean()
    th=math.radians(p['rot']); s=1/6
    R=np.array([[math.cos(th),-math.sin(th)],[math.sin(th),math.cos(th)]])
    X,Y=TO3310.transform(lon,lat)
    d=R@np.array([X-Xc,Y-Yc])*s
    return (p['tx']+d[0], p['ty']+d[1])

# rural anchors: real WGS84 -> design metres
ANCH=[
 (37.78,-122.42,4500,14000),
 (36.30,-121.80,3500,7800),
 (37.88,-121.92,13000,18000),
 (36.12,-115.17,23000,13000),
 (36.02,-114.74,26000,13700),
 (35.50,-115.40,20000,4500),
 (34.05,-118.24,14000,5500),
 (34.25,-116.90,20000,5000),
 (38.30,-121.50,9000,20000),
]
ANCH_PROJ=[(TO3310.transform(lo,la)[0],TO3310.transform(lo,la)[1],x,y) for la,lo,x,y in ANCH]
OVERRIDE={
 'C01':(13000,18000),'C02':(3200,7500),'C03':(22800,18000),'C04':(25500,9000),'C05':(19000,3500),
 'C06':(8000,3200),'C07':(7000,19000),'C16':(23500,16000),
 'V07':(20000,17000),'V08':(23000,18300),'V09':(25000,15000),'V10':(26000,13700),'V11':(19500,14500),
 'V12':(21000,16000),'V13':(24000,16500),'X01':(5500,12500),'X02':(16500,5500),
}
def rural_xy(lat,lon):
    X,Y=TO3310.transform(lon,lat)
    best=min(ANCH_PROJ,key=lambda a: (X-a[0])**2+(Y-a[1])**2)
    return (best[2]+(X-best[0])/6.0, best[3]+(Y-best[1])/6.0)

DELETE={'S02':'optional driving school; unsourced and no main-story gate; HD keeps the Doherty hub (S01) for the act','S03':'optional Zero missions; unsourced hobby shop; 100% completion only','C15':'optional Catalina strand; unsourced cabin; geography represented by Whetstone/Angel Pine','C08':'optional Catalina robbery strand; low visual/worldbuilding; rural texture covered by county labels','C09':'optional Catalina robbery strand; low visual/worldbuilding; rural texture covered by county labels','C10':'optional Catalina robbery strand; low visual/worldbuilding; rural texture covered by county labels','C11':'optional Catalina robbery strand; low visual/worldbuilding; rural texture covered by county labels','C12':'town scenery only; low visual/worldbuilding; county seat function represented by county label','C13':'town scenery only; low visual/worldbuilding; county label covers it','V03':'1992 status not_built (Treasure Island opened 1993-10-26); optional safehouse with no story role','V14':'1992 status not_built (Luxor opened 1993-10-15); optional safehouse with no story role','X02':'1992 status not_built (I-105 opened 1993); extra context row, no unique mission gate'}

def main():
    rows=[]
    for _,r in raw.iterrows():
        rid=str(r['id']); lat=float(r['lat']); lon=float(r['lon'])
        mission=str(r['mission_dependency'])
        required=mission.lower().startswith('main story')
        region='LA' if rid.startswith('L') else ('SF' if rid.startswith('S') else ('LV' if rid.startswith('V') else 'rural'))
        pname={'LA':'la','SF':'sf','LV':'vegas'}.get(region)
        xy=patch_xy(lat,lon,pname) if pname else None
        method='patch_affine'
        if xy is None:
            if rid in OVERRIDE: xy=OVERRIDE[rid]; method='rural_anchor_override'
            else: xy=rural_xy(lat,lon); method='rural_anchor_local_scale'
        x,y=xy; x,y,snap=snap_land(x,y)
        rows.append(dict(id=rid,hd_name=str(r['proposed_hd_name']),sa_name=str(r['sa_name']),real_counterpart=str(r['real_world_counterpart']),
            lat=lat,lon=lon,status_1992=str(r['status_1992']),status_source=str(r['status_source']),mission=mission,
            visual=int(r['visual_recognizability_1_5']),world=int(r['worldbuilding_consistency_1_5']),required=required,
            region=region,x_design=round(x,1),y_design=round(y,1),x_epsg=round(E0+x,1),y_epsg=round(N0+y,1),
            snap_to_land_m=round(snap,1),placement_method=method))
    df=pd.DataFrame(rows)
    df['mission_score']=df['required'].map({True:5,False:2})
    df['priority_score']=(df['mission_score']*0.45+df['world']*0.25+df['visual']*0.20+3*0.10).round(2)
    df['decision']=df['id'].map(lambda i: 'delete' if i in DELETE else 'keep')
    def reason(row):
        if row['decision']=='delete': return DELETE[row['id']]
        if row['status_1992']=='unsourced': return 'keep: main-story location; 1992 status remains unsourced in the candidate table, so map symbol is an inferred site plan condition (see sources.md gap list)'
        if row['required']: return f'keep: main-story dependency confirmed; 1992 status {row["status_1992"]}; priority mission > worldbuilding > visual > geography'
        return f'keep: selected for visual/worldbuilding texture; 1992 status {row["status_1992"]}; not on critical path'
    df['decision_reason']=df.apply(reason,axis=1)
    # candidate table (required fields)
    cand=df[['id','hd_name','sa_name','real_counterpart','lat','lon','status_1992','status_source','mission','visual','world','region','x_design','y_design','decision']].copy()
    cand.columns=['id','landmark_hd','landmark_sa','real_counterpart','lat_wgs84','lon_wgs84','status_1992','status_source','mission_dependency','visual_recognizability_1_5','worldbuilding_consistency_1_5','region','x_design_m','y_design_m','decision']
    cand.to_csv(os.path.join(OUT,'candidates.csv'),index=False,encoding='utf-8-sig')
    dec=df[['id','hd_name','sa_name','required','mission_score','visual','world','priority_score','decision','decision_reason','status_1992']].copy()
    dec.columns=['id','landmark_hd','landmark_sa','mission_required','mission_score','visual_score','world_score','priority_score','decision','reason','status_1992']
    dec.to_csv(os.path.join(OUT,'decisions.csv'),index=False,encoding='utf-8-sig')
    # GeoJSON of kept + deleted? Map only kept; include decision property
    feats=[]
    for _,r in df.iterrows():
        if r['decision']!='keep': continue
        feats.append(dict(type='Feature',properties=dict(layer='landmark',id=r['id'],name=r['hd_name'],sa_name=r['sa_name'],
            region=r['region'],status_1992=r['status_1992'],mission_required=bool(r['required']),visual=int(r['visual']),
            worldbuilding=int(r['world']),priority_score=float(r['priority_score']),placement_method=r['placement_method']),
            geometry=mapping(Point(r['x_epsg'],r['y_epsg']))))
    fc=dict(type='FeatureCollection',name='landmarks',crs=dict(type='name',properties=dict(name='urn:ogc:def:crs:EPSG::3310')),features=feats)
    with open(os.path.join(OUT,'landmarks.geojson'),'w',encoding='utf-8') as f: json.dump(fc,f,ensure_ascii=False,separators=(',',':'))
    summary={'candidates':len(df),'keep':int((df.decision=='keep').sum()),'delete':int((df.decision=='delete').sum()),
        'unsourced_total':int((df.status_1992=='unsourced').sum()),'unsourced_total_pct':round(100*(df.status_1992=='unsourced').mean(),1),
        'unsourced_kept':int(((df.status_1992=='unsourced')&(df.decision=='keep')).sum()),
        'mission_required':int(df.required.sum()),'mission_required_kept':int(((df.required)&(df.decision=='keep')).sum()),
        'water_snapped':int((df.snap_to_land_m>1).sum()),'max_snap_m':float(df.snap_to_land_m.max())}
    json.dump(summary,open(os.path.join(OUT,'stage4_summary.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
    print(json.dumps(summary,ensure_ascii=False,indent=2))
    print(df[['id','region','x_design','y_design','snap_to_land_m','decision']].to_string())
if __name__=='__main__': main()

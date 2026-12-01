
# -*- coding: utf-8 -*-
"""Final validation for all deliverables; writes validation/final_checks.json."""
import json,os,re,sys,math,xml.etree.ElementTree as ET
import numpy as np
from shapely.geometry import shape,LineString,Point
from scipy.spatial import cKDTree
ROOT=r'D:\SAHD-Bench\df41'; VAL=os.path.join(ROOT,'validation')
checks={}
def loadj(rel):
    p=os.path.join(ROOT,rel)
    fc=json.load(open(p,encoding='utf-8'))
    return fc
# files
for rel in ['00_scale/00_scale.md','01_terrain/terrain.geojson','01_terrain/hydro.geojson','02_roads/roads.geojson','03_urban/urban.gdml','03_urban/urban.geojson','04_landmarks/candidates.csv','04_landmarks/decisions.csv','04_landmarks/landmarks.geojson','05_naming/naming.md','06_map/map.svg']:
    p=os.path.join(ROOT,rel); checks.setdefault('files',{})[rel]=dict(exists=os.path.exists(p),bytes=os.path.getsize(p) if os.path.exists(p) else 0)
# terrain/hydro
terr=loadj('01_terrain/terrain.geojson'); hyd=loadj('01_terrain/hydro.geojson'); roads=loadj('02_roads/roads.geojson'); urb=loadj('03_urban/urban.geojson'); lm=loadj('04_landmarks/landmarks.geojson')
def layers(fc): 
    d={}
    for f in fc['features']: d[f['properties'].get('layer')]=d.get(f['properties'].get('layer'),0)+1
    return d
checks['layers']={'terrain':layers(terr),'hydro':layers(hyd),'roads':layers(roads),'urban':layers(urb),'landmarks':layers(lm)}
checks['crs']={k:fc.get('crs') for k,fc in [('terrain',terr),('hydro',hyd),('roads',roads),('urban',urb),('landmarks',lm)]}
# Stage1
s1=json.load(open(os.path.join(VAL,'stage1_checks.json'),encoding='utf-8'))
checks['stage1']=s1
# roads
classes=set(f['properties']['class'] for f in roads['features'])
checks['roads']={
 'count':len(roads['features']),'classes':sorted(classes),
 'lanes_all_positive':all(int(f['properties'].get('lanes',0))>0 for f in roads['features']),
 'length_km':round(sum(f['properties']['length_m'] for f in roads['features'])/1000,1),
 'intercity':sum(1 for f in roads['features'] if f['properties'].get('region')=='intercity'),
 'tiger_source':sum(1 for f in roads['features'] if 'TIGER' in str(f['properties'].get('source',''))),
 'grade_treated':sum(1 for f in roads['features'] if f['properties'].get('treatment') in ('tunnel','cut_and_fill','steep_street','bridge')),
 'bridges':sum(1 for f in roads['features'] if f['properties'].get('bridge')),
 'roundabouts':sum(1 for f in roads['features'] if 'roundabout' in json.dumps(f['properties']).lower()),
}
# isolated endpoints (nearest other endpoint >50m both ends)
pts=[]; owners=[]
for i,f in enumerate(roads['features']):
    g=f['geometry']; lines=[g['coordinates']] if g['type']=='LineString' else g['coordinates']
    for line in lines:
        if len(line)>=2: pts.append(line[0]); owners.append((i,0)); pts.append(line[-1]); owners.append((i,1))
P=np.array(pts); tree=cKDTree(P)
d,idx=tree.query(P,k=4)
iso=set()
for j,(di,ii) in enumerate(zip(d[:,1:].min(1),idx[:,1:].min(1))):
    if di>50: iso.add(owners[j][0])
checks['roads']['isolated_features']=len(iso)
# urban areas
areas=[]
for f in urb['features']:
    if f['properties']['layer']=='urban_area': areas.append((f['properties']['city'],f['properties']['area_km2']))
base={'San Fierro':1.54,'Las Venturas':2.23,'Los Santos':2.50}
checks['urban']={'areas':areas,'ratios':{c:round(a/base[c],2) for c,a in areas},
 'all_2_5_to_4':all(2.5<=a/base[c]<=4 for c,a in areas),
 'districts':layers(urb).get('urban_district',0),'parcels':layers(urb).get('urban_parcel',0),'steep_dead_ends':layers(urb).get('steep_dead_end',0),
 'resort_parcels':sum(1 for f in urb['features'] if f['properties'].get('kind')=='resort_parking_parcel'),
 'port_industrial':sum(1 for f in urb['features'] if f['properties'].get('kind')=='port_industrial_zone')}
# landscape format
import shapely
for f in urb['features']:
    if f['properties']['layer']=='urban_area':
        g=shape(f['geometry']); minx,miny,maxx,maxy=g.bounds
        checks['urban'].setdefault('bounds_km',{})[f['properties']['city']]=[round((maxx-minx)/1000,2),round((maxy-miny)/1000,2)]
# landmarks csvs
import pandas as pd
cand=pd.read_csv(os.path.join(ROOT,'04_landmarks','candidates.csv'))
dec=pd.read_csv(os.path.join(ROOT,'04_landmarks','decisions.csv'))
checks['landmarks']={'candidates':len(cand),'decisions':len(dec),'keep':int((dec.decision=='keep').sum()),'delete':int((dec.decision=='delete').sum()),
 'unsourced_total':int((cand.status_1992=='unsourced').sum()),'unsourced_pct':round(100*(cand.status_1992=='unsourced').mean(),1),
 'unsourced_kept':int(((cand.status_1992=='unsourced')&(cand.decision=='keep')).sum()),
 'mission_required':int((dec.mission_required==True).sum()),'mission_kept':int(((dec.mission_required==True)&(dec.decision=='keep')).sum()),
 'all_decisions_reason':bool(dec.reason.notna().all())}
# gdml parse
try:
    tree=ET.parse(os.path.join(ROOT,'03_urban','urban.gdml')); root=tree.getroot(); checks['urban']['gdml_valid']=True; checks['urban']['gdml_features']=len(root)
except Exception as e:
    checks['urban']['gdml_valid']=False; checks['urban']['gdml_error']=str(e)
# svg parse and layer checks
try:
    from lxml import etree
    st=etree.parse(os.path.join(ROOT,'06_map','map.svg'))
    ids=st.xpath('//*[@id]/@id')
    checks['map']={'valid_xml':True,'layer_ids':sorted(set(ids)),'bytes':os.path.getsize(os.path.join(ROOT,'06_map','map.svg'))}
    checks['map']['has_scale']=all(x in ids for x in ['scale_bar','north_arrow','labels','landmarks'])
    checks['map']['has_layers']=all(x in ids for x in ['terrain_elevation_bands','terrain_relief','hydro_rivers','roads_interstate','urban_area'])
    txt=open(os.path.join(ROOT,'06_map','map.svg'),encoding='utf-8').read()
    checks['map']['azimuth_315']='azimuth 315' in txt
    checks['map']['altitude_35']='altitude 35' in txt
    checks['map']['scale_1_150']='1:150,000' in txt
    checks['map']['no_raster_satellite']=txt.count('data:image/png;base64')==1  # only hillshade
except Exception as e:
    checks['map']={'valid_xml':False,'error':str(e)}
# stage stats
for nm in ['stage1_stats','stage2_stats','stage3_stats']:
    p=os.path.join(VAL,nm+'.json')
    if os.path.exists(p): checks[nm]=json.load(open(p,encoding='utf-8'))
json.dump(checks,open(os.path.join(VAL,'final_checks.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print(json.dumps(checks,ensure_ascii=False,indent=2)[:6000])

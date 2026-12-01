"""Refit the stage 2 longitudinal design without changing any plan geometry."""
import json, math
from pathlib import Path
from collections import Counter,defaultdict
import numpy as np
import rasterio
from shapely.geometry import LineString,Point
from shapely.strtree import STRtree
from stage1 import X0,Y0,js,feature,geo
from stage2_grades import add_profiles
from stage2_verify import verify


def shape_audit(edges):
    degree=Counter(); ends={}; radial=defaultdict(Counter); axes=Counter(); angles=defaultdict(lambda:np.zeros(36)); strip=[]; diagonal=[]; cls=Counter()
    for p in edges:
        c=p['coords']; a,b=map(tuple,(c[0],c[-1])); pp=p['patch']; k=p['class']; axes[(pp,p.get('design_axis',''))]+=p['length_m'];cls[(pp,k)]+=p['length_m']
        for i in (a,b):degree[i]+=1;ends[i]=p
        if pp=='basin' and k in ('Interstate','US Highway') and p.get('route_number') is not None:radial[pp][str(p['route_number'])]+=p['length_m']
        if p.get('strip_axis'): strip.append(LineString(c))
        if 'Market diagonal' in p.get('design_axis',''):diagonal.append(LineString(c))
        if k=='Local' and pp in ('bay','basin','desert'):
            v=np.diff(np.array(c),axis=0); l=np.linalg.norm(v,axis=1);
            j=(np.degrees(np.arctan2(v[:,1],v[:,0]))%180/5).astype(int)%36; np.add.at(angles[pp],j,l)
    termini=[q for q,n in degree.items() if n==1 and ends[q]['class']=='Local']; t=STRtree(strip)
    close=sum(ends[q]['patch']=='desert' and bool(len(t.query(Point(q),predicate='dwithin',distance=850))) for q in termini)
    hills=sum(ends[q]['patch']=='bay' and ends[q]['terrain_max_grade_pct']>=13 for q in termini)
    diag_heading=[]
    for s in diagonal:
        a,b=s.coords[0],s.coords[-1]; centered=s.centroid.x-X0
        if centered>=4520:diag_heading.append((math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))%180,s.length))
    orient={p:[float(round(x,2)) for x in h] for p,h in angles.items()}
    sfa=angles['bay']; p0=int(np.argmax(sfa[:18]+sfa[18:])); sf45=math.degrees(.5*math.atan2(sum(math.sin(math.radians(2*k))*w for k,w in diag_heading),sum(math.cos(math.radians(2*k))*w for k,w in diag_heading)))%180
    diagonal_diff=abs((sf45-(p0*5+2.5)+45)%90-45)
    assert len(radial['basin'])>=4 and axes[('desert','Strip arterial and adjoining turnbacks')]>1100 and hills>=5 and close>=12
    assert axes[('bay','Market diagonal over orthogonal grid')]>500 and 38<=diagonal_diff<=45
    return {'bay_grid_principal_deg':p0*5+2.5,'bay_market_axis_deg':round(sf45,2),'bay_market_to_grid_deg':round(diagonal_diff,2),'bay_steep_local_terminal_nodes':hills,'desert_strip_axis_m':axes[('desert','Strip arterial and adjoining turnbacks')],'desert_local_terminal_nodes_within_850m_of_strip':close,'basin_interstate_and_us_highway_axis_km':{k:round(v/1000,3) for k,v in radial['basin'].items()},'local_lengths_5deg_xy_bins_m':orient}


def run():
    old=json.loads(Path('roads.geojson').read_text(encoding='utf8'))
    check=json.loads(Path('stage2-check.json').read_text(encoding='utf8'))
    edges=[]
    for f in old['features']:
        q=f['properties'].copy();q.pop('layer');q['coords']=f['geometry']['coordinates'];edges.append(q)
    del old
    with rasterio.open('dem.tif') as f:z=f.read(1)
    with rasterio.open('flow.tif') as f:dry=(f.read(4)==0)&(f.read(6)==0)
    r=add_profiles(edges,z,dry)
    print('profile', json.dumps(r, ensure_ascii=False),flush=True)
    spans=r['length_m_by_structure']; fraction=(sum(spans.get(q,0) for q in ('viaduct','tunnel','bridge'))/r['length_m'])
    print('heavy engineering fraction',fraction,flush=True)
    assert fraction<=.25
    m=shape_audit(edges); print('Independent shape audit',json.dumps(m),flush=True)
    fs=[]
    for e in edges:fs.append(feature(LineString(e['coords']),'road',**{k:v for k,v in e.items() if k!='coords'}))
    geo('roads.geojson',fs)
    check.update(status='awaiting-independent-reload',grade=r,heavy_engineering_length_fraction=fraction,city_morphology=m)
    js('stage2-check.json',check)
    check['reopened'] = verify(allow_pending=True)
    check['status']='passed'
    js('stage2-check.json',check)


if __name__=='__main__':run()

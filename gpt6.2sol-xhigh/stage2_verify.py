"""Verify delivered road vectors and per-edge engineering profiles independently."""
import json,math
from pathlib import Path
from collections import Counter,defaultdict
import networkx as nx
import numpy as np
from shapely.geometry import shape


def verify(*, allow_pending=False):
    roads=json.loads(Path('roads.geojson').read_text(encoding='utf8'))
    check=json.loads(Path('stage2-check.json').read_text(encoding='utf8'))
    assert roads['crs']['properties']['name']=='EPSG:3310'
    assert check['status']=='passed' or (allow_pending and check['status']=='awaiting-independent-reload'); ids=set();gg=nx.Graph();primary=nx.Graph(); zz={}; vv=Counter(); lane=Counter()
    limits=dict(zip(('Interstate','US Highway','State Route','County Road','Local'),(7,8,10,13,20)))
    seen=set(); max_grade={k:0. for k in limits}; max_s=0.; intervals=0
    for f in roads['features']:
        prop=f['properties']; coords=f['geometry']['coordinates']; a,b=map(tuple,(coords[0],coords[-1])); k=prop['class'];
        v=np.array(coords); ds=np.linalg.norm(np.diff(v,axis=0),axis=1)
        assert (ds>0).all() and a!=b and prop['id'] not in ids and type(prop['lanes']) is int and prop['lanes']>0
        ids.add(prop['id']); vv[k]+=1; lane[prop['lanes']]+=1
        assert not gg.has_edge(a,b); gg.add_edge(a,b)
        if k in ('Interstate','US Highway','State Route') or prop.get('primary_access'):primary.add_edge(a,b)
        profile=prop['profile']; z=np.asarray(profile['z_m']); s=np.asarray(profile['station_m']); d=np.diff(s); vids=profile['vertex_indices'];
        assert len(s)==len(z) and d.min()>0 and math.isclose(float(s[-1]),float(ds.sum()),abs_tol=1e-6)
        g=np.diff(z)/d*100; assert np.max(np.abs(g))<=limits[k]+1e-5
        assert np.allclose(g,profile['grade_pct'],atol=1e-7) and np.allclose(z[vids],prop['z_m'],atol=1e-8)
        max_grade[k]=max(max_grade[k],float(np.max(np.abs(g)))); max_s=max(max_s,float(max(d)));intervals+=len(d)
        for p,h in [(a,z[0]),(b,z[-1])]:
            if p not in zz:zz[p]=h
            assert abs(zz[p]-h)<1e-6
        spans=prop['structure_spans']; assert spans and abs(spans[0]['start_m'])<1e-6 and abs(spans[-1]['end_m']-s[-1])<1e-6
        assert all(abs(i['end_m']-j['start_m'])<1e-6 for i,j in zip(spans,spans[1:]))
        if k!='Local' and k!='County Road' and prop.get('patch') in ('bay','basin','range','delta','sierra'):
            assert prop.get('source_control_pages') and prop.get('tlid')
    assert set(vv)==set(limits) and len(ids)==check['roads']
    assert nx.is_connected(gg) and nx.is_connected(primary) and nx.number_of_isolates(gg)==0
    assert all(v>=10 for v in check['metrics']['density_urban_to_rural'].values())
    assert check['ring']['large_city_enclosing_expressway_cycles']==[]
    return {'geometry_edges':len(ids),'connected_components':nx.number_connected_components(gg),'isolated':0,'max_profile_grades_pct':max_grade,'intervals_verified':intervals,'max_profile_station_interval_m':max_s,'endpoint_elevations_shared':True,'all_structure_spans_complete':True}


if __name__=='__main__':
    print(json.dumps(verify(),indent=2))

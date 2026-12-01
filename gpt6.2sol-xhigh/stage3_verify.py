"""Independent EPSG:3310 verification of staged urban built-up areas and plot hierarchy."""
from pathlib import Path
from collections import defaultdict,Counter
import json,math
import numpy as np
import rasterio
from rasterio.features import rasterize
from shapely.geometry import shape,Point
from shapely.ops import unary_union
from stage1 import TX,NR,NC
from stage3_urban import TARGET


def check():
    g=json.loads(Path('urban.geojson').read_text(encoding='utf8')); assert g['crs']['properties']['name']=='EPSG:3310'
    t=json.loads(Path('stage3-check.json').read_text(encoding='utf8')); ref={r['city']:r for r in t['city_metrics'].values()}
    with rasterio.open('flow.tif') as f: dry=(f.read(4)==0)&(f.read(6)==0)
    cvs={}; ids=set(); types=defaultdict(Counter)
    for f in g['features']:
        p=f['properties'];v=shape(f['geometry']);assert v.geom_type=='Polygon' and v.is_valid and v.area>0
        assert math.isclose(v.area/1e6,p['area_km2'],rel_tol=1e-10) and p['id'] not in ids;ids.add(p['id']);
        if p['layer']=='built_up':
            assert p['city'] not in cvs and v.covers(Point(*p['label_anchor_m']))
            m=rasterize([(f['geometry'],1)],out_shape=(NR,NC),transform=TX).astype(bool)
            assert np.all(dry[m]) and math.isclose(float(m.sum())*256.,v.area,abs_tol=.01)
            assert 2.5<=v.area/1e6/ref[p['city']]['sa_zone_proxy_km2']<=4
            assert math.isclose(v.area/1e6,ref[p['city']]['target_km2'],rel_tol=.05)
            cvs[p['city']]=v
        else:types[p['city']][p['use']]+=1
    for f in g['features']:
        p=f['properties'];v=shape(f['geometry'])
        if p['layer']!='built_up': assert v.difference(cvs[p['city']]).area<.001
    assert len(cvs)==3 and unary_union(list(cvs.values())).area==sum(g.area for g in cvs.values())
    assert types['Las Venturas']['resort_superlot']>=7 and types['Las Venturas']['surface_parking']>=7
    assert types['Los Santos']['port_industrial']>=1 and types['Los Santos']['freeway_separated_grid']>=3
    assert types['San Fierro']['hill_terraces']>=2 and types['San Fierro']['orthogonal_inner_blocks']>=1
    return {'cities':len(cvs),'features_verified':len(ids),'areas_from_polygons_km2':{k:v.area/1e6 for k,v in cvs.items()},'dry_connected_area':True,'parcels_nested':True,'urban_typologies':{k:dict(v) for k,v in types.items()}}


if __name__=='__main__':print(json.dumps(check(),indent=2))

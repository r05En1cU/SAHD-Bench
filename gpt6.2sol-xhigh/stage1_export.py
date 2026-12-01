"""Export & independently validate the stage-1 products against the frozen grid."""
import json, pathlib, math
from collections import defaultdict, Counter
import numpy as np
import rasterio
from rasterio.features import rasterize
from PIL import Image
from scipy.spatial.distance import pdist
from shapely.geometry import shape
from stage1 import D,H,W,NR,NC,TX,feature,save_grid,polygons,geo,js
from stage1_coast import coast_fields,lines,indices
from stage1_hydro import build_hydro


def shade(z, dry):
    az,el=315,42
    ys,xs=np.gradient(z.astype(float),D,D)
    norm=np.sqrt(1+xs*xs+ys*ys)
    a,h=np.deg2rad([az,el]); eastern=np.sin(a)*np.cos(h); northern=np.cos(a)*np.cos(h)
    exposure=np.clip((np.sin(h)-eastern*xs+northern*ys)/norm,0,1)
    delta=exposure-np.sin(h)
    rgba=np.zeros((NR,NC,4),np.uint8)
    rgba[delta>0,:3]=[255,250,231]
    rgba[delta<0,:3]=[38,44,49]
    rgba[:,:,3]=np.clip(131*np.abs(delta)*dry,0,120).astype('uint8')
    Image.fromarray(rgba).save('hillshade.png',optimize=True)
    return {'azimuth_grid_deg':az,'altitude_deg':el,'method':'Lambertian slope shading from the conditioned DEM (not imagery)','pixel_m':D}


def export():
    a=np.load('stage1-mosaic.npz')
    ocean=a['ocean']; raw=a['z']
    z,dry,hyd,hyd_qa,flow=build_hydro(raw,a['land'],ocean,return_audit=True)
    z=z.astype('float32')
    extras,coast_qa,coast,land_geom,water_geom=coast_fields(dry,ocean,z)
    lh=sorted(land_geom.geoms if land_geom.geom_type=='MultiPolygon' else [land_geom], key=lambda p:(-p.area,p.bounds))
    chord=float(pdist(np.asarray(lh[0].convex_hull.exterior.coords)[:-1]).max()/1000)
    area=float(sum(p.area for p in lh)/1e6)
    assert 104<=area<=120 and 15.2<=chord<=17.
    spans=[(0,25),(25,75),(75,150),(150,280),(280,450),(450,650),(650,900),(900,1600)]
    assert z[dry].min()>=0 and z[dry].max()<1600
    tf=[feature(g,'land',part=i,is_main=(i==1),area_km2=g.area/1e6) for i,g in enumerate(lh,1)]
    tf.extend(feature(g,'coastline',length_m=g.length) for g in lines(coast))
    for lo,hi in spans:
        gs=polygons(dry & (z>=lo) & (z<hi))
        tf.extend(feature(g,'elevation_band',min_elev_m=lo,max_elev_exclusive_m=hi) for g in gs)
    geo('terrain.geojson',tf+extras)
    geo('hydro.geojson',hyd)
    save_grid('dem.tif',z,'float32',None)
    save_grid('dem_raw.tif',raw,'float32',None)
    with rasterio.open('flow.tif','w',driver='GTiff',crs='EPSG:3310',transform=TX,width=NC,height=NR,count=6,dtype='int32',compress='deflate',predictor=2) as f:
        for i,k in enumerate(['flow_direction','flow_accumulation','marine_accumulation','lake_id','channel_mask','ocean_mask'],1):
            f.write(np.asarray(ocean if k=='ocean_mask' else flow[k],np.int32),i); f.set_band_description(i,k)
    save_grid('spill.tif',flow['spill_elevation'],'float32',None)
    sh=shade(z,dry)
    attest=verify()
    result={'stage':1,'status':'passed','dry_land_km2':area,'main_island_km2':lh[0].area/1e6,'land_parts':len(lh),'max_axis_km':chord,'relative_sa_user_13_9':area/13.9,'relative_gta_v_user_80':area/80,'elevation_minmax_m':[float(z[dry].min()),float(z[dry].max())],'coastal_features':coast_qa,'hydrology':hyd_qa,'hillshade':sh,'independent_reload':attest}
    js('stage1-check.json',result)
    print(json.dumps(result,ensure_ascii=False,indent=2))


def load_geo(p):
    obj=json.loads(pathlib.Path(p).read_text(encoding='utf-8'))
    assert obj['crs']['properties']['name']=='EPSG:3310'
    for f in obj['features']:
        g=shape(f['geometry']); assert not g.is_empty and g.is_valid
    return obj['features']


def verify():
    t=load_geo('terrain.geojson'); h=load_geo('hydro.geojson')
    with rasterio.open('dem.tif') as f:
        assert f.transform==TX and f.crs.to_epsg()==3310 and f.shape==(NR,NC)
        z=f.read(1)
    with rasterio.open('dem_raw.tif') as f:
        raw=f.read(1)
    with rasterio.open('spill.tif') as f:
        spill=f.read(1)
    with rasterio.open('flow.tif') as f:
        assert f.transform==TX and f.crs.to_epsg()==3310 and f.shape==(NR,NC)
        d,acc,marine,lakes,channels,ocean=f.read()
    grid=(NR,NC)
    dry=~(lakes>0)&~(ocean>0)
    dg=rasterize([(f['geometry'],1) for f in t if f['properties']['layer']=='land'],out_shape=grid,transform=TX)
    assert np.array_equal(dg>0,dry)
    bg=rasterize([(f['geometry'],f['properties']['min_elev_m']+1) for f in t if f['properties']['layer']=='elevation_band'],out_shape=grid,transform=TX,dtype='uint16')
    assert np.array_equal(bg>0,dry)
    for lo,hi in sorted({(f['properties']['min_elev_m'],f['properties']['max_elev_exclusive_m']) for f in t if f['properties']['layer']=='elevation_band'}):
        assert np.array_equal(bg==lo+1,dry&(z>=lo)&(z<hi))
    wg=rasterize([(f['geometry'],f['properties']['lake_id']) for f in h if f['properties']['layer']=='lake'],out_shape=grid,transform=TX,dtype='int32')
    assert np.array_equal(wg,lakes) and np.all(spill[lakes>0]>raw[lakes>0])
    reach={f['properties']['id']:f for f in h if f['properties']['layer']=='river'}
    nodes={f['properties']['id']:f for f in h if f['properties']['layer'].startswith('river_')}
    indeg=Counter(f['properties']['to_node'] for f in reach.values())
    outgoing={f['properties']['from_node']:f for f in reach.values()}
    used=set(); mouths=set();
    moves={(0,1):1,(1,1):2,(1,0):4,(1,-1):8,(0,-1):16,(-1,-1):32,(-1,0):64,(-1,1):128}
    steps=0; minimum=10**8
    for name,f in reach.items():
        p=f['properties']; rows=f['geometry']['coordinates']
        cells=[indices(x,y) for x,y in rows]
        assert tuple(p['from_rc'])==cells[0] and tuple(p['to_rc'])==cells[-1]
        assert [rows[0],rows[-1]]==[nodes[k]['geometry']['coordinates'] for k in [p['from_node'],p['to_node']]]
        assert all(not ocean[c] and not lakes[c] for c in cells[:-1])
        if p['downstream_id'] is None:
            assert ocean[cells[-1]] and p['to_node'] not in outgoing
        else:
            assert reach[p['downstream_id']]['properties']['from_node']==p['to_node']
        for current,nxt in zip(cells,cells[1:]):
            code=moves[(nxt[0]-current[0],nxt[1]-current[1])]
            assert d[current]==code and channels[current]==1 and current not in used
            drop=float(z[current])-float(z[nxt]); assert drop>0
            minimum=min(minimum,drop); used.add(current); steps+=1
        seen=set(); ref=f
        while ref['properties']['downstream_id'] is not None:
            nxt=ref['properties']['downstream_id']; assert nxt not in seen
            seen.add(nxt); ref=reach[nxt]
        assert p['outlet_id']==ref['properties']['outlet_id']
        mouths.add(p['outlet_id'])
        if not indeg[p['from_node']]: assert nodes[p['from_node']]['properties']['layer']=='river_source'
    assert len(used)==int(channels.sum()); assert len(mouths)>=1
    assert int(acc[ocean>0].sum())==int((ocean==0).sum())
    return {'land_masks_equal':True,'elevation_band_masks_equal':True,'lake_masks_equal_and_below_spill':True,'d8_edges_verified':steps,'min_descent_m':minimum,'channels_leave_no_receiver_or_watershed':True,'all_reaches_link_to_a_marine_mouth':True,'components':len(mouths),'flow_accumulation_mass_conserved':True}


if __name__=='__main__':
    import sys
    if '--verify' in sys.argv:
        print(json.dumps(verify(),indent=2))
    else:
        export()

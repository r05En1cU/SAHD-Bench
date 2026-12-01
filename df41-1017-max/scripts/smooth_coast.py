
# -*- coding: utf-8 -*-
"""Smooth the raster coastline into a cartographic vector shoreline and rasterize back."""
import numpy as np, os, sys, json
from PIL import Image
import rasterio.features
from rasterio.transform import from_origin
from shapely.geometry import shape, mapping, Polygon, MultiPolygon
from shapely.ops import unary_union
sys.path.insert(0,r'D:\SAHD-Bench\df41\scripts')
from lib_terrain import PX,W,H,E0,N0,INTERIM,elev_colors,hillshade

def chaikin(coords, it=3):
    coords=list(map(tuple,coords))
    for _ in range(it):
        if len(coords)<4: break
        new=[coords[0]]
        for i in range(len(coords)-1):
            p,q=coords[i],coords[i+1]
            new.append((0.75*p[0]+0.25*q[0],0.75*p[1]+0.25*q[1]))
            new.append((0.25*p[0]+0.75*q[0],0.25*p[1]+0.75*q[1]))
        new.append(coords[-1]); coords=new
    return coords

def smooth_ring(coords, tol=25):
    # coords in EPSG metres; chaikin then simplify
    from shapely.geometry import LineString
    ls=LineString(chaikin(coords,3))
    return list(ls.simplify(tol).coords)

def run():
    water=np.load(os.path.join(INTERIM,'water_final2.npy')).astype(bool)
    z=np.load(os.path.join(INTERIM,'dem_final2.npy')).astype(np.float32)
    land=~water
    transform=from_origin(E0,N0+H*PX,PX,PX)
    shapes=[]
    for geom,val in rasterio.features.shapes(land.astype(np.uint8),mask=land,transform=transform):
        if val!=1: continue
        g=shape(geom)
        if g.area>0.5e6: shapes.append(g)
    mp=unary_union(shapes)
    if isinstance(mp,Polygon): polys=[mp]
    else: polys=list(mp.geoms)
    print('land polys',len(polys),[round(p.area/1e6,1) for p in polys[:5]])
    out=[]
    for p in polys:
        if p.area<0.5e6: continue
        ext=smooth_ring(list(p.exterior.coords))
        holes=[]
        for h in p.interiors:
            if Polygon(h).area>0.02e6:
                holes.append(smooth_ring(list(h.coords)))
        sp=Polygon(ext,holes)
        sp=sp.buffer(35).buffer(-35)  # close pinholes / smooth
        out.append(sp)
    landpoly=unary_union(out)
    # clean make_valid
    if not landpoly.is_valid: landpoly=landpoly.buffer(0)
    # rasterize
    m=rasterio.features.rasterize([(landpoly,1)],out_shape=(H,W),transform=transform,fill=0,dtype='uint8')
    newland=m.astype(bool); newwater=~newland
    area=newland.sum()*PX*PX/1e6
    print('smooth land km2',round(area,2))
    z=np.maximum(z,0); z[newwater]=0
    np.save(os.path.join(INTERIM,'terrain_smooth.npy'),z.astype(np.float32))
    np.save(os.path.join(INTERIM,'water_smooth.npy'),newwater)
    from shapely.geometry import mapping
    fc=dict(type='FeatureCollection',features=[dict(type='Feature',properties=dict(layer='land',area_km2=round(landpoly.area/1e6,2)),geometry=mapping(landpoly))])
    with open(os.path.join(INTERIM,'land_smooth.geojson'),'w',encoding='utf-8') as f: json.dump(fc,f)
    hs=hillshade(z,newwater); rgb=elev_colors(z).astype(np.float32)
    outim=np.clip(rgb*(0.58+0.62*hs)[...,None],0,255).astype(np.uint8); outim[newwater]=(31,67,84)
    Image.fromarray(np.flipud(outim)).save(os.path.join(INTERIM,'design_terrain_smooth.png'))
    Image.fromarray((np.flipud(newwater)*255).astype(np.uint8)).save(os.path.join(INTERIM,'water_smooth_mask.png'))
    print('saved')
if __name__=='__main__': run()


# -*- coding: utf-8 -*-
"""Regenerate land_smooth.geojson with south-origin affine (row 0 = design y=0)."""
import numpy as np, os, json
import rasterio.features
from rasterio.transform import Affine
from shapely.geometry import shape, mapping
from shapely.ops import unary_union
ROOT=r'D:\SAHD-Bench\df41'
PX=12.5; W,H=2400,1800; E0,N0=-360000,-180000
water=np.load(os.path.join(ROOT,'data','interim','water_smooth.npy')).astype(bool)
land=~water
TR=Affine(PX,0,E0,0,PX,N0)
polys=[]
for geom,val in rasterio.features.shapes(land.astype(np.uint8),mask=land,transform=TR):
    if val!=1: continue
    g=shape(geom)
    if g.area>2e5: polys.append(g)
merged=unary_union(polys)
fc=dict(type='FeatureCollection',features=[dict(type='Feature',properties=dict(layer='land',area_km2=round(merged.area/1e6,2)),geometry=mapping(merged))])
json.dump(fc,open(os.path.join(ROOT,'data','interim','land_smooth.geojson'),'w',encoding='utf-8'),ensure_ascii=False)
print('land_smooth geojson centroid',merged.centroid.x+360000,merged.centroid.y+180000,'area',merged.area/1e6)

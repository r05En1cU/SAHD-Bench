
# -*- coding: utf-8 -*-
"""Final coast v2: smooth island envelope + source-derived bay/LA water, no source footprint cuts."""
import numpy as np, os, sys, math, json
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, binary_closing, binary_opening, label
from scipy.interpolate import splprep, splev
from shapely.geometry import Polygon, MultiPolygon, shape, mapping
from shapely.ops import unary_union
import rasterio.features
sys.path.insert(0,r'D:\SAHD-Bench\df41\scripts')
from lib_terrain import (PX,W,H,E0,N0,ENVELOPE,sample_patch,polygon_mask,elev_colors,hillshade,INTERIM)
from compose3 import OVERLAYS

def smooth_envelope(pts, n=500):
    pts=np.array(pts,dtype=float)
    # periodic spline
    tck,u=splprep([pts[:,0],pts[:,1]],s=0,per=True,k=3)
    uu=np.linspace(0,1,n,endpoint=False)
    x,y=splev(uu,tck)
    # add gentle coastline irregularity (deterministic, terrain-independent)
    phase=np.linspace(0,2*np.pi,n,endpoint=False)
    # local normal
    dx=np.gradient(x); dy=np.gradient(y); norm=np.hypot(dx,dy)+1e-9
    nx=-dy/norm; ny=dx/norm
    amp=100*np.sin(phase*7+0.7)+60*np.sin(phase*13+2.1)
    x=x+nx*amp; y=y+ny*amp
    return list(zip(x,y))

def mask_from_poly(poly):
    img=Image.new('L',(W,H),0); d=ImageDraw.Draw(img)
    d.polygon([(x/PX,y/PX) for x,y in poly],fill=255)
    return np.asarray(img,np.float32)/255

def run():
    z=np.load(os.path.join(INTERIM,'dem_design.npy')).astype(np.float32)
    env=smooth_envelope(ENVELOPE)
    envm=mask_from_poly(env)>0.5
    water=~envm
    # source-derived water, but only in explicit coastal zones to avoid footprint cuts
    # SF bay + delta zone: broad polygon that contains the bay and opens west/north outside envelope
    sf_zone=[(0,23000),(0,5000),(7000,4500),(19000,8000),(20000,17000),(15000,23000),(6000,23000)]
    la_zone=[(7000,0),(19000,0),(20000,9000),(12000,13000),(7000,11000)]
    zones={'sf':PZ(sf_zone),'la':PZ(la_zone)}
    for k in ['sf','coast','la']:
        p=OVERLAYS[k]
        x0,x1,y0,y1,oz=sample_patch(p)
        full=np.full((H,W),np.nan,np.float32); full[y0:y1,x0:x1]=oz
        cov=np.isfinite(full)
        src=(cov)&(full<=0)
        water |= src
        print(k,'zone water km2',src.sum()*PX*PX/1e6)
    # clean
    water=binary_closing(water,np.ones((3,3)),iterations=1)
    water=binary_opening(water,np.ones((3,3)),iterations=1)
    wf=gaussian_filter(water.astype(np.float32),1.5)
    water=(wf>0.5)|(~envm)
    # keep all components; drop tiny water specks
    lab,n=label(water); sizes=np.bincount(lab.ravel()); sizes[0]=0
    keep=np.zeros_like(water)
    for i in range(1,n+1):
        if sizes[i]>=30: keep|=(lab==i)
    water=keep
    # set z to 0 on water
    z=np.maximum(z,0); z[water]=0
    land=~water
    area=land.sum()*PX*PX/1e6
    print('land km2',area,'water km2',water.sum()*PX*PX/1e6)
    yy,xx=np.nonzero(land); pts=np.stack([xx*PX,yy*PX],1)
    if len(pts)>200000: pts=pts[np.random.choice(len(pts),200000,replace=False)]
    c=pts.mean(0); ww,v=np.linalg.eigh(np.cov((pts-c).T)); ax=v[:,np.argmax(ww)]; proj=(pts-c)@ax
    print('axis km',(proj.max()-proj.min())/1000)
    np.save(os.path.join(INTERIM,'dem_final2.npy'),z.astype(np.float32))
    np.save(os.path.join(INTERIM,'water_final2.npy'),water)
    with open(os.path.join(INTERIM,'envelope_smooth.json'),'w') as f: json.dump([[round(x,1),round(y,1)] for x,y in env],f)
    hs=hillshade(z,water); rgb=elev_colors(z).astype(np.float32)
    out=np.clip(rgb*(0.58+0.62*hs)[...,None],0,255).astype(np.uint8); out[water]=(31,67,84)
    Image.fromarray(np.flipud(out)).save(os.path.join(INTERIM,'design_terrain_final2.png'))
    Image.fromarray((np.flipud(water)*255).astype(np.uint8)).save(os.path.join(INTERIM,'water_final2_mask.png'))
    print('saved')

def PZ(pts):
    img=Image.new('L',(W,H),0); ImageDraw.Draw(img).polygon([(x/PX,y/PX) for x,y in pts],fill=1)
    return np.asarray(img,bool)
if __name__=='__main__': run()


# -*- coding: utf-8 -*-
"""Island DEM v3: base + feathered footprint overlays, with influence polygons."""
import numpy as np, os, math, sys
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, binary_closing, binary_opening, distance_transform_edt
sys.path.insert(0, r'D:\SAHD-Bench\df41\scripts')
import lib_terrain as LT
from lib_terrain import (PX,W,H,E0,N0,SRC_SCALE,VELEV,ENVELOPE,sample_patch,TO3310,
    polygon_mask,elev_colors,hillshade,INTERIM)

BASE = dict(bbox=(-121.15,-119.35,35.70,36.95), tx=13900., ty=10800., rot=0.0, coastal=False)
OVERLAYS = {
 'sf': dict(bbox=(-122.72,-121.55,37.40,38.35), tx=9300., ty=13500., rot=0.0, coastal=True, prio=1.10,
    influence=[(300,22300),(300,7800),(6500,7400),(9500,9300),(13500,9600),(16000,11500),(17200,13000),(17200,22300)]),
 'coast': dict(bbox=(-122.05,-121.45,35.85,36.65), tx=4300., ty=7500., rot=0.0, coastal=True, prio=1.00,
    influence=[(0,14500),(0,400),(8500,300),(8600,8000),(7600,14500),(5000,15000)]),
 'la': dict(bbox=(-118.60,-117.95,33.68,34.30), tx=13500., ty=5500., rot=0.0, coastal=True, prio=1.08,
    influence=[(8500,0),(8500,9800),(11500,11000),(18000,10800),(18000,0)]),
 'vegas': dict(bbox=(-115.45,-114.85,35.95,36.45), tx=22900., ty=13000., rot=18.0, coastal=False, prio=0.95,
    influence=[(18500,8000),(19000,17000),(26800,17300),(27200,12000),(26500,8000)]),
 'mojave': dict(bbox=(-117.85,-115.75,34.05,35.35), tx=21500., ty=5500., rot=0.0, coastal=False, prio=0.55,
    influence=[(15000,0),(15500,8500),(22000,10500),(29200,9800),(29200,0)]),
}

def footprint_mask(p):
    lonw,lone,lats,latn = p['bbox']
    cs=[(lonw,lats),(lone,lats),(lone,latn),(lonw,latn)]
    xy=np.array([TO3310.transform(lo,la) for lo,la in cs])
    Xc,Yc=xy.mean(0); th=math.radians(p['rot'])
    rel=xy-np.array([Xc,Yc]); R=np.array([[math.cos(th),-math.sin(th)],[math.sin(th),math.cos(th)]])
    d=(R@rel.T).T*SRC_SCALE
    pts=[((p['tx']+x)/PX, (p['ty']+y)/PX) for x,y in d]
    img=Image.new('L',(W,H),0); ImageDraw.Draw(img).polygon(pts,fill=255)
    m=np.asarray(img,np.float32)/255
    # erode by ~700 m so overlay doesn't rely on last sample and seam is softened
    er=1200.0/PX
    m=(gaussian_filter(m, er/2.0)>0.55).astype(np.float32)
    return m

def run():
    env=polygon_mask(ENVELOPE,feather_m=0.0)
    bx0,bx1,by0,by1,bz=sample_patch(BASE)
    base=np.full((H,W),np.nan,np.float32); base[by0:by1,bx0:bx1]=bz
    valid=np.isfinite(base)
    ind=distance_transform_edt(~valid,return_distances=False,return_indices=True)
    base[~valid]=base[tuple(ind[:,~valid])]
    base=np.maximum(base,0)
    print('base coverage',valid.mean())
    zsum=base.astype(np.float64).copy(); wsum=np.ones((H,W),np.float64)
    water_w=np.zeros((H,W),np.float64)
    for k,p in OVERLAYS.items():
        x0,x1,y0,y1,oz=sample_patch(p)
        ozf=np.full((H,W),np.nan,np.float32); ozf[y0:y1,x0:x1]=oz
        cov=np.isfinite(ozf)
        fm=footprint_mask(p)
        inf=polygon_mask(p['influence'],feather_m=2200.0)
        alpha=fm*inf*p['prio']
        # zero where no data
        alpha=np.where(cov,alpha,0.0)
        ozv=np.where(cov,np.maximum(ozf,0),base)
        zsum+=ozv*alpha; wsum+=alpha
        if p['coastal']:
            water_w+=np.where(cov&(ozf<=0),alpha,0.0)
        print(k,'alpha>0.5 km2',round((alpha>0.5).sum()*PX*PX/1e6,1),'coverage in influence',round(((cov&(inf>0.5)).sum()/max((inf>0.5).sum(),1)),3))
    z=zsum/wsum
    water=(water_w>0.46)|(env<0.5)
    w=water.astype(np.uint8)
    w=binary_closing(w,np.ones((3,3)),iterations=1)
    w=binary_opening(w,np.ones((3,3)),iterations=1)
    water=w.astype(bool)|(env<0.5)
    z=np.maximum(z*VELEV,0); z[water]=0
    zs=gaussian_filter(z,0.7); zs[water]=0
    zs=np.clip(zs,0,2600)
    land=(~water).sum()*PX*PX/1e6
    print('land km2',land,'peak',zs.max())
    yy,xx=np.nonzero(~water); pts=np.stack([xx*PX,yy*PX],1)
    if len(pts)>200000: pts=pts[np.random.choice(len(pts),200000,replace=False)]
    c=pts.mean(0); ww,v=np.linalg.eigh(np.cov((pts-c).T)); ax=v[:,np.argmax(ww)]
    proj=(pts-c)@ax
    print('longest axis km',(proj.max()-proj.min())/1000,'bearing',math.degrees(math.atan2(ax[1],ax[0])))
    np.save(os.path.join(INTERIM,'dem_design.npy'),zs.astype(np.float32))
    np.save(os.path.join(INTERIM,'water_design.npy'),water)
    np.save(os.path.join(INTERIM,'env_design.npy'),env)
    hs=hillshade(zs,water); rgb=elev_colors(zs).astype(np.float32)
    out=np.clip(rgb*(0.58+0.62*hs)[...,None],0,255).astype(np.uint8); out[water]=(31,67,84)
    Image.fromarray(np.flipud(out)).save(os.path.join(INTERIM,'design_terrain_v3.png'))
    print('saved')
if __name__=='__main__': run()

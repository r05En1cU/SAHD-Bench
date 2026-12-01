
# -*- coding: utf-8 -*-
"""Recompute water mask from source coastal patches (independent of terrain blend alpha)."""
import numpy as np, os, sys, json, math
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, binary_closing, binary_opening, label
sys.path.insert(0,r'D:\SAHD-Bench\df41\scripts')
from lib_terrain import PX,W,H,ENVELOPE,sample_patch,polygon_mask,elev_colors,hillshade,INTERIM
from compose3 import OVERLAYS, footprint_mask

def run():
    z=np.load(os.path.join(INTERIM,'dem_design.npy')).astype(np.float32)
    env=polygon_mask(ENVELOPE,feather_m=0.0)
    water=(env<0.5)
    masks={}
    for k in ['sf','coast','la']:
        p=OVERLAYS[k]
        x0,x1,y0,y1,oz=sample_patch(p)
        fm=footprint_mask(p)
        full=np.full((H,W),np.nan,np.float32); full[y0:y1,x0:x1]=oz
        cov=np.isfinite(full)
        srcw=np.where(cov&(full<=0),fm,0)>0.5
        masks[k]=srcw
        water |= srcw
        print(k,'water km2',srcw.sum()*PX*PX/1e6)
    # clean speckle, keep channels
    water=binary_closing(water,np.ones((3,3)),iterations=1)
    water=binary_opening(water,np.ones((3,3)),iterations=1)
    wf=gaussian_filter(water.astype(np.float32),1.2)
    water=(wf>0.45)|(env<0.5)
    # re-open tiny isolated water
    lab,n=label(water)
    sizes=np.bincount(lab.ravel()); sizes[0]=0
    keep=np.zeros_like(water)
    for i in range(1,n+1):
        if sizes[i]>25: keep|=(lab==i)
    water=keep
    z=np.maximum(z,0); z[water]=0
    land=~water
    area=land.sum()*PX*PX/1e6
    print('land km2',area,'water km2',water.sum()*PX*PX/1e6)
    yy,xx=np.nonzero(land); pts=np.stack([xx*PX,yy*PX],1)
    if len(pts)>200000: pts=pts[np.random.choice(len(pts),200000,replace=False)]
    c=pts.mean(0); ww,v=np.linalg.eigh(np.cov((pts-c).T)); ax=v[:,np.argmax(ww)]; proj=(pts-c)@ax
    print('axis km',(proj.max()-proj.min())/1000)
    np.save(os.path.join(INTERIM,'dem_final.npy'),z.astype(np.float32))
    np.save(os.path.join(INTERIM,'water_final.npy'),water)
    hs=hillshade(z,water); rgb=elev_colors(z).astype(np.float32)
    out=np.clip(rgb*(0.58+0.62*hs)[...,None],0,255).astype(np.uint8); out[water]=(31,67,84)
    Image.fromarray(np.flipud(out)).save(os.path.join(INTERIM,'design_terrain_final.png'))
    print('saved final')
if __name__=='__main__': run()

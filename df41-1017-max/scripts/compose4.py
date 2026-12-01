
# -*- coding: utf-8 -*-
"""Island DEM v4: proper weighted overlay replacement + coastline water mask."""
import numpy as np, os, math, sys
from PIL import Image
from scipy.ndimage import gaussian_filter, binary_closing, binary_opening, distance_transform_edt
sys.path.insert(0, r'D:\SAHD-Bench\df41\scripts')
import lib_terrain as LT
from lib_terrain import (PX,W,H,SRC_SCALE,VELEV,ENVELOPE,sample_patch,polygon_mask,
    elev_colors,hillshade,INTERIM,TO3310)
from compose3 import BASE, OVERLAYS, footprint_mask

def run():
    env=polygon_mask(ENVELOPE,feather_m=0.0)
    bx0,bx1,by0,by1,bz=sample_patch(BASE)
    base=np.full((H,W),np.nan,np.float32); base[by0:by1,bx0:bx1]=bz
    valid=np.isfinite(base)
    ind=distance_transform_edt(~valid,return_distances=False,return_indices=True)
    base[~valid]=base[tuple(ind[:,~valid])]
    base=np.maximum(base,0)
    print('base coverage',valid.mean(),'base max',base.max())
    zs=np.zeros((H,W),np.float64); wsum=np.zeros((H,W),np.float64)
    water_score=np.zeros((H,W),np.float64); land_score=np.zeros((H,W),np.float64)
    # base weight fills gaps
    zs += base
    wsum += 1.0
    for k,p in OVERLAYS.items():
        x0,x1,y0,y1,oz=sample_patch(p)
        ozf=np.full((H,W),np.nan,np.float32); ozf[y0:y1,x0:x1]=oz
        cov=np.isfinite(ozf)
        fm=footprint_mask(p)
        inf=polygon_mask(p['influence'],feather_m=3000.0)
        alpha=np.clip(fm*inf,0,1)
        alpha=np.where(cov,alpha,0.0)
        ozv=np.where(cov,np.maximum(ozf,0),base)
        zs += ozv*alpha
        wsum += alpha
        if p['coastal']:
            water_score += np.where(cov&(ozf<=0),alpha,0.0)
            land_score += np.where(cov&(ozf>0),alpha,0.0)
        print(k,'max alpha km2',round((alpha>0.5).sum()*PX*PX/1e6,1),'mean alpha',round(float(alpha.mean()),4))
    # normalize weights: base is one unit, overlay weights replace it
    over_w = wsum-1.0
    excess = np.maximum(over_w-1.0,0.0)
    scale = np.where(over_w>1.0, 1.0/np.maximum(over_w,1e-9), 1.0)
    z = np.where(wsum>1.0, zs/wsum, zs)  # if overlays exceed 1, normalized; else base+partial overlay
    # when over_w<1: zs = base + sum(overlay*alpha), base weight 1; this overweights base (total>1) slightly.
    # Correct: use base*(1-over_w) + overlays, for over_w<=1
    mask_lo = over_w<=1.0
    z[mask_lo] = base[mask_lo]*(1-over_w[mask_lo]) + (zs[mask_lo]-base[mask_lo])
    # water decision
    water=(water_score > np.maximum(land_score,0.0)+0.02) & (water_score>0.28)
    water |= (env<0.5)
    # smooth water boundary
    wf=gaussian_filter(water.astype(np.float32),1.6)
    water=(wf>0.5)|(env<0.5)
    z=np.maximum(z*VELEV,0); z[water]=0
    # light smoothing
    zs2=gaussian_filter(z,0.6); zs2[water]=0
    zs2=np.clip(zs2,0,2400)
    land=(~water).sum()*PX*PX/1e6
    print('land km2',land,'peak',zs2.max())
    yy,xx=np.nonzero(~water); pts=np.stack([xx*PX,yy*PX],1)
    if len(pts)>200000: pts=pts[np.random.choice(len(pts),200000,replace=False)]
    c=pts.mean(0); ww,v=np.linalg.eigh(np.cov((pts-c).T)); ax=v[:,np.argmax(ww)]
    proj=(pts-c)@ax
    print('axis km',(proj.max()-proj.min())/1000,'bearing',math.degrees(math.atan2(ax[1],ax[0])))
    np.save(os.path.join(INTERIM,'dem_design.npy'),zs2.astype(np.float32))
    np.save(os.path.join(INTERIM,'water_design.npy'),water)
    np.save(os.path.join(INTERIM,'env_design.npy'),env)
    hs=hillshade(zs2,water); rgb=elev_colors(zs2).astype(np.float32)
    out=np.clip(rgb*(0.58+0.62*hs)[...,None],0,255).astype(np.uint8); out[water]=(31,67,84)
    Image.fromarray(np.flipud(out)).save(os.path.join(INTERIM,'design_terrain_v4.png'))
    # city anchors sample elevation
    for nm,(cx,cy) in {'SF':(4500,14000),'LV':(23000,13000),'LS':(14000,5500)}.items():
        r=int(cy/PX); c=int(cx/PX); print('anchor',nm,'z',float(zs2[r,c]),'water',bool(water[r,c]))
    print('saved v4')
if __name__=='__main__': run()


# -*- coding: utf-8 -*-
"""Island DEM v5: elevation reconciliation (offset) + wide feather blending."""
import numpy as np, os, math, sys
from PIL import Image
from scipy.ndimage import gaussian_filter, distance_transform_edt
sys.path.insert(0, r'D:\SAHD-Bench\df41\scripts')
from lib_terrain import (PX,W,H,VELEV,ENVELOPE,sample_patch,polygon_mask,elev_colors,hillshade,INTERIM)
from compose3 import BASE, OVERLAYS, footprint_mask

def run():
    env=polygon_mask(ENVELOPE,feather_m=0.0)
    bx0,bx1,by0,by1,bz=sample_patch(BASE)
    base=np.full((H,W),np.nan,np.float32); base[by0:by1,bx0:bx1]=bz
    valid=np.isfinite(base)
    ind=distance_transform_edt(~valid,return_distances=False,return_indices=True)
    base[~valid]=base[tuple(ind[:,~valid])]
    base=np.maximum(base,0)
    print('base max',round(float(base.max()),1),'mean',round(float(base.mean()),1))
    zs=base.astype(np.float64).copy(); wsum=np.ones((H,W),np.float64)
    water_score=np.zeros((H,W),np.float64); land_score=np.zeros((H,W),np.float64)
    stats={}
    for k,p in OVERLAYS.items():
        x0,x1,y0,y1,oz=sample_patch(p)
        ozf=np.full((H,W),np.nan,np.float32); ozf[y0:y1,x0:x1]=oz
        cov=np.isfinite(ozf)
        fm=footprint_mask(p)
        inf=polygon_mask(p['influence'],feather_m=6000.0)
        alpha=np.clip(fm*inf,0,1); alpha=np.where(cov,alpha,0.0)
        land=cov&(ozf>2)
        shift=0.0
        if p['coastal']:
            # match land only, using overlap zone where both have data
            sel=(alpha>0.25)&land
            if sel.sum()>1000:
                shift=float(np.median(base[sel]-np.maximum(ozf[sel],0)))
                shift=float(np.clip(shift,-250,250))
        ozv=np.where(cov,np.maximum(ozf,0)+shift,base)
        zs+=ozv*alpha; wsum+=alpha
        if p['coastal']:
            water_score+=np.where(cov&(ozf<=0),alpha,0)
            land_score+=np.where(cov&(ozf>2),alpha,0)
        stats[k]=dict(shift=round(shift,1),alpha_km2=round((alpha>0.5).sum()*PX*PX/1e6,1))
        print(k,stats[k])
    over=np.maximum(wsum-1.0,0.0)
    z=base*(1-over)+ (zs-base)
    hi=over>1.0
    z[hi]=(zs[hi]-base[hi])/over[hi]
    water=(water_score>np.maximum(land_score,0)+0.02)&(water_score>0.28)
    water|=(env<0.5)
    # smooth water edge, keep gate open
    wf=gaussian_filter(water.astype(np.float32),1.8)
    water=(wf>0.5)|(env<0.5)
    z=np.maximum(z*VELEV,0); z[water]=0
    z=gaussian_filter(z,0.6); z[water]=0
    z=np.clip(z,0,2400)
    land=(~water).sum()*PX*PX/1e6
    print('land km2',land,'peak',round(float(z.max()),1))
    yy,xx=np.nonzero(~water); pts=np.stack([xx*PX,yy*PX],1)
    if len(pts)>200000: pts=pts[np.random.choice(len(pts),200000,replace=False)]
    c=pts.mean(0); ww,v=np.linalg.eigh(np.cov((pts-c).T)); ax=v[:,np.argmax(ww)]
    proj=(pts-c)@ax
    print('axis km',(proj.max()-proj.min())/1000,'bearing',math.degrees(math.atan2(ax[1],ax[0])))
    np.save(os.path.join(INTERIM,'dem_design.npy'),z.astype(np.float32))
    np.save(os.path.join(INTERIM,'water_design.npy'),water)
    np.save(os.path.join(INTERIM,'env_design.npy'),env)
    hs=hillshade(z,water); rgb=elev_colors(z).astype(np.float32)
    out=np.clip(rgb*(0.58+0.62*hs)[...,None],0,255).astype(np.uint8); out[water]=(31,67,84)
    Image.fromarray(np.flipud(out)).save(os.path.join(INTERIM,'design_terrain_v5.png'))
    for nm,(cx,cy) in {'SF':(4500,14000),'LV':(23000,13000),'LS':(14000,5500)}.items():
        r=int(cy/PX); cc=int(cx/PX); print('anchor',nm,'z',round(float(z[r,cc]),1),'water',bool(water[r,cc]))
    print('saved v5')
if __name__=='__main__': run()

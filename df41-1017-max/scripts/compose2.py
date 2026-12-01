
# -*- coding: utf-8 -*-
"""Island DEM v2: coherent real Sierra/central-California base + real metro/big-sur overlays."""
import numpy as np, os, math
from PIL import Image
from scipy.ndimage import gaussian_filter, distance_transform_edt
import sys
sys.path.insert(0, r'D:\SAHD-Bench\df41\scripts')
from lib_terrain import (PX,W,H,SHEET_W,SHEET_H,E0,N0,SRC_SCALE,VELEV,ENVELOPE,
    sample_patch, polygon_mask, elev_colors, hillshade, INTERIM, TO3310)
import lib_terrain as LT

BASE = dict(bbox=(-120.90,-119.00,36.45,37.65), tx=14400., ty=10900., rot=0.0, coastal=False)
OVERLAYS = {
 'sf': dict(bbox=(-122.68,-121.58,37.45,38.30), tx=9500., ty=14000., rot=0.0, coastal=True,
    zone=[(100,22200),(100,7300),(7000,6900),(9800,9400),(14500,9900),(18700,12800),(18700,22200)], prio=1.0),
 'coast': dict(bbox=(-122.02,-121.53,35.90,36.62), tx=4200., ty=7100., rot=0.0, coastal=True,
    zone=[(0,14600),(0,1000),(8200,600),(8200,7600),(7600,14800)], prio=0.9),
 'la': dict(bbox=(-118.55,-118.05,33.70,34.25), tx=13500., ty=5000., rot=0.0, coastal=True,
    zone=[(7800,300),(7800,9700),(11900,11600),(19400,11100),(19500,8500),(19500,300)], prio=1.0),
 'vegas': dict(bbox=(-115.35,-114.95,36.00,36.35), tx=22900., ty=13000., rot=18.0, coastal=False,
    zone=[(17600,7300),(17900,18800),(28800,19200),(29000,12500),(27800,7600)], prio=0.95),
 'mojave': dict(bbox=(-117.75,-115.85,34.15,35.30), tx=21500., ty=5500., rot=0.0, coastal=False,
    zone=[(15200,0),(15500,8300),(22000,10300),(29200,10000),(29200,0)], prio=0.55),
}

def run():
    env = polygon_mask(ENVELOPE, feather_m=0.0)
    # base
    bx0,bx1,by0,by1,bz = sample_patch(BASE)
    base = np.full((H,W), np.nan, np.float32)
    base[by0:by1,bx0:bx1] = bz
    # fill base outside coverage using nearest valid
    valid = np.isfinite(base)
    print('base coverage', valid.mean())
    if not valid.all():
        ind = distance_transform_edt(~valid, return_distances=False, return_indices=True)
        base[~valid] = base[tuple(ind[:,~valid])]
    z = base.astype(np.float64).copy()
    z = np.maximum(z,0)
    # overlays
    alphas = {}
    water_w = np.zeros((H,W), np.float64)
    weight_sum = np.ones((H,W), np.float64)  # base weight
    z_sum = z.copy()  # base contribution
    coverage_warn=[]
    for k,p in OVERLAYS.items():
        x0,x1,y0,y1,oz = sample_patch(p)
        zone = polygon_mask(p['zone'], feather_m=1100.0)
        alpha = zone * p['prio']
        alphas[k]=alpha
        # build full overlay grid
        ozf = np.full((H,W), np.nan, np.float32)
        ozf[y0:y1,x0:x1]=oz
        cov = np.isfinite(ozf)
        # if zone alpha high but no data, warn
        miss = (alpha>0.3)&(~cov)
        if miss.sum()>500: coverage_warn.append((k,int(miss.sum())))
        # fallback for missing overlay data: use base
        ozv = np.where(cov, np.maximum(ozf,0), z)
        # weight normalized by coverage, but preserve water signal
        a = np.where(cov, alpha, 0.0)
        z_sum += ozv * a
        weight_sum += a
        if p['coastal']:
            water_w += (np.where(cov & (ozf<=0), a, 0.0))
    z = z_sum/weight_sum
    # water from overlays
    relative_water = water_w/weight_sum
    water = (relative_water > 0.50) | (env < 0.5)
    # smooth coast water mask a little; remove single-cell holes
    from scipy.ndimage import binary_closing, binary_opening, median_filter
    w = water.astype(np.uint8)
    w = binary_closing(w, structure=np.ones((3,3)), iterations=1)
    w = binary_opening(w, structure=np.ones((3,3)), iterations=1)
    # only allow modifications inside/near envelope
    water = w.astype(bool) | (env<0.5)
    # re-impose water at 0
    z = np.maximum(z*VELEV,0)
    z[water]=0
    # light smoothing, avoid smoothing coast
    zs = gaussian_filter(z, 0.7)
    zs[water]=0
    # clip tiny high spikes from blending
    zs = np.clip(zs,0,3200)
    print('water warnings', coverage_warn)
    land_area=(~water).sum()*PX*PX/1e6
    print('land km2',land_area,'peak',zs.max())
    np.save(os.path.join(INTERIM,'dem_design.npy'), zs.astype(np.float32))
    np.save(os.path.join(INTERIM,'water_design.npy'), water)
    np.save(os.path.join(INTERIM,'env_design.npy'), env)
    # stats + preview
    yy,xx=np.nonzero(~water); pts=np.stack([xx*PX,yy*PX],1)
    if len(pts)>200000: pts=pts[np.random.choice(len(pts),200000,replace=False)]
    c=pts.mean(0); ww,v=np.linalg.eigh(np.cov((pts-c).T)); ax=v[:,np.argmax(ww)]
    proj=(pts-c)@ax
    print('longest axis km',(proj.max()-proj.min())/1000,'bearing',math.degrees(math.atan2(ax[1],ax[0])))
    hs=hillshade(zs,water)
    rgb=elev_colors(zs).astype(np.float32)
    shade=(0.58+0.62*hs)[...,None]
    out=np.clip(rgb*shade,0,255).astype(np.uint8); out[water]=(31,67,84)
    Image.fromarray(out).save(os.path.join(INTERIM,'design_terrain_v2.png'))
    print('saved v2')
    # per-city alpha coverage
    for k,a in alphas.items(): print(k,'alpha>0.5 km2',((a>0.5).sum()*PX*PX/1e6))

if __name__=='__main__': run()

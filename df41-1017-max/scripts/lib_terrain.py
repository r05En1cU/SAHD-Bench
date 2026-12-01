
# -*- coding: utf-8 -*-
"""Terrain compositor: builds the fictional San Andreas island from real SRTM 1-arcsec DEM.
Design plane: EPSG:3310, 30,000 x 22,500 m, 2400 x 1800 cells @ 12.5 m.
Source regions are generalized 1:6 horizontally and 1:2 vertically.
"""
import numpy as np, gzip, os, json, math
from PIL import Image, ImageDraw
from pyproj import Transformer
from scipy.ndimage import gaussian_filter, binary_closing, binary_opening, distance_transform_edt

ROOT = r"D:\SAHD-Bench\df41"
DEMDIR = os.path.join(ROOT, "data", "raw", "dem")
INTERIM = os.path.join(ROOT, "data", "interim")
os.makedirs(INTERIM, exist_ok=True)

W, H = 2400, 1800
PX = 12.5
SHEET_W = W*PX; SHEET_H = H*PX
E0, N0 = -360000.0, -180000.0   # EPSG:3310 origin of design plane SW corner
SRC_SCALE = 1.0/6.0
VELEV = 0.5

TO3310 = Transformer.from_crs(4326, 3310, always_xy=True)
TO4326 = Transformer.from_crs(3310, 4326, always_xy=True)

# ---------------- HGT tiles ----------------
_tile_cache = {}
def tile_name(lat, lon):
    ns = 'N' if lat >= 0 else 'S'
    ew = 'E' if lon >= 0 else 'W'
    return f"{ns}{abs(int(math.floor(lat))):02d}{ew}{abs(int(math.floor(lon))):03d}"

def load_tile(name):
    if name in _tile_cache: return _tile_cache[name]
    p = os.path.join(DEMDIR, name + '.hgt.gz')
    if not os.path.exists(p): return None
    with gzip.open(p,'rb') as f: raw = f.read()
    a = np.frombuffer(raw, dtype='>i2').reshape(3601,3601).astype(np.float32)
    a[a < -1000] = 0.0
    _tile_cache[name] = a
    return a

def sample_lonlat(lon, lat):
    """Vectorized bilinear sampling of SRTM tiles. lon/lat arrays same shape. Returns meters, nan outside."""
    lon = np.asarray(lon, dtype=np.float64); lat = np.asarray(lat, dtype=np.float64)
    out = np.full(lon.shape, np.nan, np.float32)
    lat_min, lat_max = float(np.nanmin(lat)), float(np.nanmax(lat))
    lon_min, lon_max = float(np.nanmin(lon)), float(np.nanmax(lon))
    lat0s = range(int(np.floor(lat_min))-0, int(np.floor(lat_max))+1)
    lon0s = range(int(np.floor(lon_min))-0, int(np.floor(lon_max))+1)
    for la0 in lat0s:
        for lo0 in lon0s:
            nm = f"{'N' if la0>=0 else 'S'}{abs(la0):02d}{'E' if lo0>=0 else 'W'}{abs(lo0):03d}"
            arr = load_tile(nm)
            if arr is None: continue
            # tile covers lat la0..la0+1, lon lo0..lo0+1; row0=north
            m = (lat >= la0) & (lat <= la0+1) & (lon >= lo0) & (lon <= lo0+1)
            if not m.any(): continue
            rr = (la0 + 1 - lat[m]) * 3600.0
            cc = (lon[m] - lo0) * 3600.0
            r0 = np.clip(np.floor(rr).astype(np.int32), 0, 3599)
            c0 = np.clip(np.floor(cc).astype(np.int32), 0, 3599)
            fr = rr - r0; fc = cc - c0
            v = (arr[r0,c0]*(1-fr)*(1-fc) + arr[r0+1,c0]*fr*(1-fc) +
                 arr[r0,c0+1]*(1-fr)*fc + arr[r0+1,c0+1]*fr*fc)
            out[m] = v
    return out

# ---------------- patches ----------------
# bbox: lon_w, lon_e, lat_s, lat_n ; design center tx,ty in metres; rotation degrees
PATCHES = {
 'sf': dict(bbox=(-122.68,-121.58,37.45,38.30), tx=9500., ty=14000., rot=0.0,
            coastal=True, zone=[(1000,21500),(1000,8000),(6500,7900),(9000,10000),(13500,10300),(17500,11800),(17900,21500)]),
 'coast': dict(bbox=(-122.02,-121.53,35.90,36.62), tx=4200., ty=7100., rot=0.0,
            coastal=True, zone=[(900,13700),(100,12500),(900,10000),(1500,7000),(900,4200),(2000,2400),(7600,2600),(8000,6000),(7600,9000),(8000,12500),(7600,13800)]),
 'la': dict(bbox=(-118.55,-118.05,33.70,34.25), tx=13500., ty=5000., rot=0.0,
            coastal=True, zone=[(8900,9000),(9000,0),(18000,0),(18000,9300),(17000,10800),(13000,10700),(11500,10200),(9000,9800)]),
 'vegas': dict(bbox=(-115.35,-114.95,36.00,36.35), tx=22900., ty=13000., rot=18.0,
            coastal=False, zone=[(18500,7800),(18500,17500),(26500,17800),(27300,15000),(27000,10000),(24500,8800)]),
 'central': dict(bbox=(-121.45,-119.75,35.95,37.45), tx=16400., ty=10800., rot=0.0,
            coastal=False, zone=[(9000,7000),(9200,19000),(18500,20000),(26000,18500),(26500,8000),(20500,6000),(15000,6500)]),
 'mojave': dict(bbox=(-117.75,-115.85,34.15,35.30), tx=21500., ty=5500., rot=0.0,
            coastal=False, zone=[(14500,0),(15000,7200),(18500,9000),(27000,8500),(27500,0)]),
}

# Island envelope polygon in metres (design plane)
ENVELOPE = [(2000,21100),(1150,19800),(1300,18300),(1900,17000),(900,15700),(1300,14100),
 (700,12600),(1200,10800),(800,9200),(1700,7600),(1400,6200),(2500,4700),(4300,3400),
 (6500,2400),(9000,1650),(12000,1250),(15000,1200),(18500,1650),(21800,2600),(24100,4300),
 (26000,6700),(27100,9200),(27400,11900),(26900,14200),(27300,16600),(26000,18800),
 (23800,20300),(20700,21100),(17400,20900),(14200,21400),(11300,20900),(8100,21100),(5000,20900)]

# priority for overlap tie-breaking
PRIORITY = {'sf':1.00,'coast':0.95,'la':0.98,'vegas':0.93,'central':0.60,'mojave':0.55}

def polygon_mask(poly, shape=(H,W), feather_m=0.0):
    img = Image.new('L', (shape[1], shape[0]), 0)
    d = ImageDraw.Draw(img)
    pts = [((x)/PX, (y)/PX) for (x,y) in poly]
    d.polygon(pts, fill=255)
    m = np.asarray(img, dtype=np.float32)/255.0
    if feather_m>0:
        sig = feather_m/PX/2.0
        m = gaussian_filter(m, sig)
        # renormalize interior plateau
        m = np.clip((m-0.02)/0.96,0,1)
    return m

def patch_grid(p):
    """Return design-coordinate arrays for the patch sample subset, and bbox slice."""
    lonw,lone,lats,latn = p['bbox']
    # source projected rectangle corners
    cs = [(lonw,lats),(lone,lats),(lone,latn),(lonw,latn)]
    xy = np.array([TO3310.transform(lo,la) for lo,la in cs])
    Xc = xy[:,0].mean(); Yc = xy[:,1].mean()
    th = math.radians(p['rot'])
    # design rectangle center is tx,ty
    s = SRC_SCALE
    # transformed corners relative to center
    rel = xy - np.array([Xc,Yc])
    R = np.array([[math.cos(th),-math.sin(th)],[math.sin(th),math.cos(th)]])
    d = (R @ rel.T).T * s
    xs = d[:,0] + p['tx']; ys = d[:,1] + p['ty']
    x0=max(0,int(math.floor(xs.min()/PX))-1); x1=min(W,int(math.ceil(xs.max()/PX))+1)
    y0=max(0,int(math.floor(ys.min()/PX))-1); y1=min(H,int(math.ceil(ys.max()/PX))+1)
    return x0,x1,y0,y1,Xc,Yc,th

def sample_patch(p):
    lonw,lone,lats,latn = p['bbox']
    x0,x1,y0,y1,Xc,Yc,th = patch_grid(p)
    yy,xx = np.mgrid[y0:y1, x0:x1]
    X = (xx+0.5)*PX; Y = (yy+0.5)*PX
    dx = X - p['tx']; dy = Y - p['ty']
    s = SRC_SCALE
    srcX = Xc + (math.cos(th)*dx + math.sin(th)*dy)/s
    srcY = Yc + (-math.sin(th)*dx + math.cos(th)*dy)/s
    lon,lat = TO4326.transform(srcX, srcY)
    z = sample_lonlat(lon,lat)
    return x0,x1,y0,y1,z

def build():
    # envelope mask
    env = polygon_mask(ENVELOPE, feather_m=0.0)
    # zone weight maps
    zone_w = {}
    for k,p in PATCHES.items():
        zone_w[k] = polygon_mask(p['zone'], feather_m=900.0)*PRIORITY[k]
    # sample each patch, accumulate
    acc = np.zeros((H,W), np.float64)
    wsum = np.zeros((H,W), np.float64)
    water_vote = np.zeros((H,W), np.float64)
    coastal_w = np.zeros((H,W), np.float64)
    land_acc = np.zeros((H,W), np.float64)
    land_w = np.zeros((H,W), np.float64)
    for k,p in PATCHES.items():
        x0,x1,y0,y1,z = sample_patch(p)
        zw = zone_w[k][y0:y1,x0:x1]
        valid = np.isfinite(z) & (zw>0.001)
        land = valid & (z>0) if p['coastal'] else valid
        water = valid & (z<=0) if p['coastal'] else np.zeros_like(valid)
        # accumulate land
        land_acc[y0:y1,x0:x1] += np.where(land, np.maximum(z,0)*zw, 0)
        land_w[y0:y1,x0:x1] += np.where(land, zw, 0)
        # water vote for coastal patches, weighted
        if p['coastal']:
            water_vote[y0:y1,x0:x1] += np.where(water, zw, 0)
            coastal_w[y0:y1,x0:x1] += zw
        # track total sampling weight for fallback
        wsum[y0:y1,x0:x1] += np.where(valid, zw, 0)
    # initial elevation weighted mean of land samples; fallback nearest via distance transform of land_w
    z = np.zeros((H,W), np.float64)
    m = land_w>1e-5
    z[m] = land_acc[m]/land_w[m]
    # fill unsampled land areas with nearest sampled land elevation (only inside envelope)
    uns = (env>0.5) & (~m)
    if uns.any():
        # nearest index
        ind = distance_transform_edt(~m, return_distances=False, return_indices=True)
        z[uns] = z[tuple(ind[:,uns])]
    # water: outside envelope or coastal water dominant
    water = env < 0.5
    coastal_frac = water_vote/(coastal_w+1e-9)
    water |= (env>0.5) & (coastal_w>0.3) & (coastal_frac>0.52)
    # if water from source, set elevation 0
    z[water] = 0.0
    # vertical scale (flatten 2x) and integer-ish
    z = np.maximum(z*VELEV, 0.0)
    # smooth seams lightly (blend zones) - 2 cells = 25 m design
    z_s = gaussian_filter(z, sigma=0.9)
    # keep coast sharp
    z_s[water]=0.0
    # close small water holes / open tiny land bridges inside bay? use median-ish
    return z_s.astype(np.float32), water, env, coastal_frac

def hillshade(z, water, az=315.0, alt=35.0, ve=3.0):
    zz = z.astype(np.float32).copy()
    gy,gx = np.gradient(zz*ve, PX, PX)
    slope=np.arctan(np.hypot(gx,gy)); aspect=np.arctan2(-gx,gy)
    azr=np.radians(360-az+90); altr=np.radians(alt)
    hs=np.sin(altr)*np.cos(slope)+np.cos(altr)*np.sin(slope)*np.cos(azr-aspect)
    hs=np.clip(hs,0,1)
    # soften water
    hs[water]=0.55
    return hs

def elev_colors(z):
    # discrete real elevation bands (metres); designed low-saturation cartographic palette
    bands=[(0,'#dfe8dc'),(30,'#d6e2d1'),(80,'#c9d9c4'),(150,'#bfd0b2'),
           (250,'#c8cba8'),(400,'#d4c89e'),(600,'#d9bd94'),(850,'#d8b08b'),
           (1150,'#cda18a'),(1500,'#c8b0a6'),(2000,'#e3dedb')]
    out=np.zeros(z.shape+(3,),np.uint8)
    from matplotlib.colors import to_rgb
    for i in range(len(bands)-1):
        lo,c0=bands[i]; hi,c1=bands[i+1]
        m=(z>=lo)&(z<hi)
        t=np.clip((z[m]-lo)/max(hi-lo,1),0,1)
        out[m]=(np.array(to_rgb(c0))*255*(1-t[:,None])+np.array(to_rgb(c1))*255*t[:,None]).astype(np.uint8)
    c=bands[-1][1]; out[z>=bands[-1][0]]=(np.array(to_rgb(c))*255).astype(np.uint8)
    return out

def preview(z,water,name='design_terrain.png'):
    hs=hillshade(z,water)
    rgb=elev_colors(z).astype(np.float32)
    shade=(0.58+0.62*hs)[...,None]
    out=np.clip(rgb*shade,0,255).astype(np.uint8)
    out[water]=(31,67,84)
    Image.fromarray(np.flipud(out)).save(os.path.join(INTERIM,name))
    print('wrote',name)

if __name__ == '__main__':
    z,water,env,cf = build()
    land = (~water)
    area = land.sum()*PX*PX/1e6
    print('land area km2',area,'water km2',water.sum()*PX*PX/1e6)
    print('z range',float(z.min()),float(z.max()))
    # longest axis of land: PCA on land pixel coords
    yy,xx=np.nonzero(land)
    pts=np.stack([xx*PX,yy*PX],1)
    pts=pts[np.random.choice(len(pts),min(200000,len(pts)),replace=False)]
    c=pts.mean(0); cov=np.cov((pts-c).T); w,v=np.linalg.eigh(cov)
    ax=v[:,np.argmax(w)]
    proj=(pts-c)@ax
    print('longest axis approx km', (proj.max()-proj.min())/1000, 'bearing deg', math.degrees(math.atan2(ax[1],ax[0])))
    np.save(os.path.join(INTERIM,'dem_design.npy'), z)
    np.save(os.path.join(INTERIM,'water_design.npy'), water)
    np.save(os.path.join(INTERIM,'env_design.npy'), env)
    preview(z,water)
    # print key stats
    for k,p in PATCHES.items():
        print(k, patch_grid(p))

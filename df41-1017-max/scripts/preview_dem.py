
import numpy as np, gzip, os
from PIL import Image
ROOT=r"D:\SAHD-Bench\df41"
DEM=os.path.join(ROOT,'data','raw','dem')

def read_hgt(tile):
    p=os.path.join(DEM,tile+'.hgt.gz')
    with gzip.open(p,'rb') as f: raw=f.read()
    a=np.frombuffer(raw,dtype='>i2').reshape(3601,3601).astype(np.float32)
    a[a<-1000]=0
    return a

def tile_coords(tile):
    ns=tile[0]; ew=tile[3]
    lat0=int(tile[1:3])*(1 if ns=='N' else -1)
    lon0=int(tile[4:7])*(-1 if ew=='W' else 1)
    # row 0 is north lat0+1, col 0 west lon0
    lats=lat0+1-np.arange(3601)/3600
    lons=lon0+np.arange(3601)/3600
    return lats,lons

def sample_region(lon_min,lon_max,lat_min,lat_max,nx=800,ny=600):
    # gather required tiles
    tiles=[]
    for lat in range(int(np.floor(lat_min)), int(np.ceil(lat_max))):
        for lon in range(int(np.floor(lon_min)), int(np.ceil(lon_max))):
            ns='N' if lat>=0 else 'S'; ew='E' if lon>=0 else 'W'
            t=f"{ns}{abs(lat):02d}{ew}{abs(lon):03d}"
            if os.path.exists(os.path.join(DEM,t+'.hgt.gz')): tiles.append(t)
    out=np.full((ny,nx),0,np.float32)
    for t in tiles:
        a=read_hgt(t); lats,lons=tile_coords(t)
        # destination lat grid (north to south)
        dlat=np.linspace(lat_max,lat_min,ny)
        dlon=np.linspace(lon_min,lon_max,nx)
        # find inside
        im=np.clip(np.searchsorted(-lats,-dlat),0,3600)
        jm=np.clip(np.searchsorted(lons,dlon),0,3600)
        # just use nearest neighbor for preview
        vals=a[np.ix_(im,jm)]
        mask=(dlat[:,None]>=lats[-1])&(dlat[:,None]<=lats[0])&(dlon[None,:]>=lons[0])&(dlon[None,:]<=lons[-1])
        out=np.where(mask,vals,out)
    return out

def hillshade(z, dx=30.0, dy=30.0, az=315, alt=35):
    z=np.asarray(z,dtype=np.float32)
    gy,gx=np.gradient(z*1.5,dy,dx)
    slope=np.arctan(np.hypot(gx,gy))
    aspect=np.arctan2(-gx,gy)
    azr=np.radians(360-az+90); altr=np.radians(alt)
    hs=np.sin(altr)*np.cos(slope)+np.cos(altr)*np.sin(slope)*np.cos(azr-aspect)
    return np.clip(hs,0,1)

def colorize(z):
    bands=[(0,(214,226,208)),(100,(199,216,188)),(250,(190,205,168)),(500,(206,202,166)),(800,(213,194,164)),(1200,(206,183,162)),(1600,(195,173,163)),(2200,(232,232,232))]
    rgb=np.zeros(z.shape+(3,),np.uint8)
    for i in range(len(bands)-1):
        lo,c0=bands[i]; hi,c1=bands[i+1]
        m=(z>=lo)&(z<hi)
        t=np.clip((z[m]-lo)/(hi-lo),0,1)
        rgb[m]=(np.array(c0)*(1-t[:,None])+np.array(c1)*t[:,None]).astype(np.uint8)
    rgb[z>=bands[-1][0]]=bands[-1][1]
    return rgb

def save_preview(name,bbox,nx=900,ny=650):
    z=sample_region(*bbox,nx,ny)
    hs=hillshade(z)
    rgb=colorize(z)
    shade=(0.55+0.65*hs)[...,None]
    out=np.clip(rgb*shade,0,255).astype(np.uint8)
    # mark water dark blue (z<=0)
    out[z<=0]=(48,88,108)
    Image.fromarray(out).save(os.path.join(ROOT,'data','interim','preview_'+name+'.png'))
    print(name,'z',z.min(),z.max())

regions={
 'sf':(-122.75,-121.45,37.60,38.45),
 'bigsur':(-122.15,-121.45,35.75,36.65),
 'la':(-118.65,-117.85,33.60,34.40),
 'vegas':(-115.45,-114.80,35.90,36.50),
 'delta':(-122.05,-121.25,37.85,38.55),
 'central':(-121.6,-119.3,35.5,38.1),
 'mojave':(-117.8,-115.8,33.9,35.5),
}
for k,b in regions.items():
    try:save_preview(k,b)
    except Exception as e: print('ERR',k,e)

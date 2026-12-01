p=r'D:\SAHD-Bench\df41\scripts\build_roads.py'
s=open(p,encoding='utf-8').read()
# add env mask and clip helper after landbuf definitions
ins="""
from PIL import Image, ImageDraw
_img=Image.new('L',(W,H),0); _d=ImageDraw.Draw(_img)
_d.polygon([(x/PX,y/PX) for x,y in envpts],fill=255)
ENVM=np.asarray(_img)>0
def clip_by_mask(ls, klass):
    # densify and split by allowed raster mask
    import shapely
    length=ls.length
    if length>80000: return []
    n=max(2,int(length/25)+1)
    coords=[ls.interpolate(i*length/(n-1)) for i in range(n)]
    allowed=[]
    for p in coords:
        x=p.x-E0; y=p.y-N0
        c=int(x//PX); r=int(y//PX)
        if not(0<=r<H and 0<=c<W): allowed.append(False); continue
        if klass in ('Interstate','US Highway','State Route'): allowed.append(bool(ENVM[r,c]))
        else: allowed.append(bool(LAND_ARR[r,c]))
    out=[]; start=None
    for i,a in enumerate(allowed+[False]):
        if a and start is None: start=i
        if (not a) and start is not None:
            seg=coords[start:i]
            if len(seg)>=2:
                g=LineString(seg)
                if g.length>=20: out.append(g.simplify(6,preserve_topology=True))
            start=None
    return out
"""
# need W,H imported; add LAND_ARR after z/water load
s=s.replace("from compose3 import OVERLAYS\nROOT=", "from compose3 import OVERLAYS\nfrom lib_terrain import PX as _PX,W as _W,H as _H\nROOT=")
s=s.replace("landpoly=unary_union([shape(f['geometry']) for f in landfc['features']])\nlandbuf=landpoly.buffer(60)",
            "landpoly=unary_union([shape(f['geometry']) for f in landfc['features']])\nlandbuf=landpoly.buffer(60)\nLAND_ARR=np.load(os.path.join(INTERIM,'water_smooth.npy'))==False")
# insert helper after envpoly defined
s=s.replace("highbuf=envpoly.buffer(-20)", "highbuf=envpoly.buffer(-20)\n"+ins)
old="""                        dls=LineString(coords)
                        # clipping: highways may bridge water; others land only
                        clipgeom=highbuf if klass in ('Interstate','US Highway','State Route') else landbuf
                        cg=dls.intersection(clipgeom)
                        if cg.is_empty: continue
                        for part in line_parts(cg):
                            if part.length<20: continue
                            part=part.simplify(6,preserve_topology=True)
                            if part.length<20: continue"""
new="""                        dls=LineString(coords)
                        for part in clip_by_mask(dls,klass):
                            if part.length<20: continue"""
assert old in s
s=s.replace(old,new)
open(p,'w',encoding='utf-8').write(s)
print('patched clip')

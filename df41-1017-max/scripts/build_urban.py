
# -*- coding: utf-8 -*-
"""Stage 3: infer urban areas from road density + 1990 population, write urban.gdml."""
import numpy as np, os, sys, json, math, collections, xml.etree.ElementTree as ET
from PIL import Image
from scipy.ndimage import gaussian_filter, label, distance_transform_edt
from shapely.geometry import shape, mapping, Point, LineString, Polygon, MultiPolygon, box
from shapely.ops import unary_union, polygonize
import rasterio.features
from rasterio.transform import Affine, from_origin
sys.path.insert(0,r'D:\SAHD-Bench\df41\scripts')
from lib_terrain import PX,W,H,E0,N0,INTERIM
ROOT=r'D:\SAHD-Bench\df41'; OUT=os.path.join(ROOT,'03_urban'); os.makedirs(OUT,exist_ok=True); VAL=os.path.join(ROOT,'validation')
land=~np.load(os.path.join(INTERIM,'water_smooth.npy')).astype(bool)
z=np.load(os.path.join(INTERIM,'terrain_smooth.npy')).astype(float)
roads=json.load(open(os.path.join(ROOT,'02_roads','roads.geojson'),encoding='utf-8'))['features']
# 25m density grid
BIN=25.0; GW=int(W*PX/BIN); GH=int(H*PX/BIN)
dens=np.zeros((GH,GW),np.float32)
for f in roads:
    wgt=1.0+min(float(f['properties'].get('density_1990',0))/8000.0,1.5)*1.5
    g=f['geometry']; lines=[g['coordinates']] if g['type']=='LineString' else g['coordinates']
    for line in lines:
        pts=np.array(line,float)
        if len(pts)<2: continue
        for i in range(len(pts)-1):
            p,q=pts[i],pts[i+1]; d=math.hypot(*(q-p))
            n=max(1,int(d/25))
            for k in range(n+1):
                t=k/n; x=p[0]+(q[0]-p[0])*t; y=p[1]+(q[1]-p[1])*t
                c=int((x-E0)/BIN); r=int((y-N0)/BIN)
                if 0<=r<GH and 0<=c<GW: dens[r,c]+=wgt*d/max(n,1)
dens=gaussian_filter(dens,sigma=7.0)
# mask to land at grid resolution
landg=np.zeros((GH,GW),bool)
for r in range(GH):
    rr=min(H-1,int(r*BIN/PX))
    for c in range(GW):
        cc=min(W-1,int(c*BIN/PX)); landg[r,c]=land[rr,cc]
# simplified landg via downsample max
landg=np.array(Image.fromarray((land*255).astype(np.uint8)).resize((GW,GH),Image.BILINEAR))>100
dens[~landg]=0
CITIES={
 'san_fierro':dict(name='San Fierro',anchor=(5000,12000),target=4.6,radius=6000,
   seeds=[('Peninsula',4700,11400),('North Shore',5100,12900),('East Bay',7700,11600),('South Bay',4500,9600),('Marin',3600,14500)]),
 'las_venturas':dict(name='Las Venturas',anchor=(23000,13000),target=6.7,radius=6000,
   seeds=[('The Strip',23100,13000),('Downtown',23500,14600),('Henderson',25200,11600),('North Las Vegas',23100,16100),('Airport',23900,12300)]),
 'los_santos':dict(name='Los Santos',anchor=(14000,5500),target=7.6,radius=7000,
   seeds=[('Central',14200,6500),('Westside',11800,6800),('South Bay / Port',14800,2800),('Eastside',16000,6400),('Vinewood Hills',12500,8500)]),
}
transform=Affine(PX,0,E0,0,PX,N0)

def poly_from_mask(mask,simplify=20):
    polys=[]
    for geom,val in rasterio.features.shapes(mask.astype(np.uint8),mask=mask,transform=Affine(BIN,0,E0,0,BIN,N0)):
        if val==1:
            g=shape(geom)
            if g.area>50000: polys.append(g)
    if not polys: return None
    return unary_union(polys).buffer(40).simplify(simplify)

def urban_polygon(c):
    ax,ay=c['anchor']; R=c['radius']; target=c['target']
    AX=E0+ax; AY=N0+ay
    yy,xx=np.mgrid[0:GH,0:GW]
    x=E0+(xx+0.5)*BIN; y=N0+(yy+0.5)*BIN
    dist=np.hypot(x-AX,y-AY)
    score=dens.copy(); score[dist>R]=0
    vals=np.sort(score[landg & (dist<R)]).ravel()
    if len(vals)==0: return None,None
    best=None; bestdiff=1e9
    for q in np.linspace(50,99.7,150):
        th=np.percentile(vals,q)
        m=(score>=th)&landg&(dist<R)
        lab,n=label(m)
        keep=np.zeros_like(m)
        for li in range(1,n+1):
            mm=lab==li
            ys,xs=np.nonzero(mm)
            cx=E0+(xs.mean()+0.5)*BIN; cy=N0+(ys.mean()+0.5)*BIN
            if math.hypot(cx-AX,cy-AY)<R and mm.sum()*BIN*BIN/1e6>0.05:
                keep|=mm
        area=keep.sum()*BIN*BIN/1e6
        diff=abs(area-target)
        if diff<bestdiff:
            bestdiff=diff; best=(q,th,keep,area)
    if best is None: return None,None
    q,th,keep,area=best
    poly=poly_from_mask(keep,simplify=18)
    if poly is None: return None,None
    poly=poly.intersection(unary_union([shape(f['geometry']) for f in json.load(open(os.path.join(INTERIM,'land_smooth.geojson'),encoding='utf-8'))['features']]))
    return poly, dict(threshold_percentile=round(float(q),1),area_target_km2=target,area_cell_km2=round(area,2),area_poly_km2=round(poly.area/1e6,2))

def district_polys(citypoly,seeds):
    yy,xx=np.mgrid[0:GH,0:GW]; x=E0+(xx+0.5)*BIN; y=N0+(yy+0.5)*BIN
    # assign full res cells to nearest seed
    bestd=np.full((GH,GW),1e18); besti=np.zeros((GH,GW),int)
    for i,(nm,sx,sy) in enumerate(seeds):
        d=np.hypot(x-(E0+sx),y-(N0+sy)); m=d<bestd; besti[m]=i; bestd[m]=d[m]
    out=[]
    for i,(nm,sx,sy) in enumerate(seeds):
        m=(besti==i)&landg
        # only cells within citypoly (approx)
        p=poly_from_mask(m,simplify=25)
        if p is None: continue
        p=p.intersection(citypoly)
        if p.area>0.02e6:
            out.append((nm,p))
    return out

def blocks_for(citykey,citypoly):
    lines=[]
    cx0,cy0,cx1,cy1=citypoly.bounds
    for f in roads:
        g=f['geometry']; ls=[g['coordinates']] if g['type']=='LineString' else g['coordinates']
        for line in ls:
            arr=np.array(line)
            if len(arr)<2: continue
            if arr[:,0].max()<cx0 or arr[:,0].min()>cx1 or arr[:,1].max()<cy0 or arr[:,1].min()>cy1: continue
            lines.append(LineString(line))
    if not lines: return []
    u=unary_union(lines)
    blocks=list(polygonize(u))
    out=[]
    for b in blocks:
        if not b.is_valid: continue
        a=b.area/1e6
        if a<0.004 or a>0.8: continue
        c=b.centroid
        if not citypoly.contains(c): continue
        kind='block'
        if citykey=='las_venturas':
            if abs(c.x-23100)<900 and 10800<c.y<16000 and a>0.035: kind='resort_parking_parcel'
        if citykey=='los_santos':
            if c.y<4200 and c.x>9500 and a>0.025: kind='port_industrial_parcel'
        if citykey=='san_fierro':
            if a>0.025 and (c.x<6000): kind='hillside_parcel'
        out.append((kind,b))
    # keep largest / important, max 20
    out.sort(key=lambda t:-t[1].area)
    return out[:20]

def dead_ends(citykey,citypoly):
    if citykey!='san_fierro': return []
    from collections import Counter
    cnt=Counter(); nodes={}
    for f in roads:
        if f['properties']['class']!='Local': continue
        g=f['geometry']; ls=[g['coordinates']] if g['type']=='LineString' else g['coordinates']
        for line in ls:
            if len(line)<2: continue
            a=(round(line[0][0]/25),round(line[0][1]/25)); b=(round(line[-1][0]/25),round(line[-1][1]/25))
            cnt[a]+=1; cnt[b]+=1; nodes.setdefault(a,line[0]); nodes.setdefault(b,line[-1])
    out=[]
    for k,n in cnt.items():
        if n!=1: continue
        x,y=nodes[k]
        if not citypoly.contains(Point(x,y)): continue
        r=int(y-N0)//1; c=int(x-E0)//1
        r=min(H-1,max(0,int((y-N0)/PX))); c=min(W-1,max(0,int((x-E0)/PX)))
        if SLOPE[r,c]>0.08: out.append((Point(x,y),SLOPE[r,c]))
    out.sort(key=lambda t:-t[1])
    return out[:20]

SLOPE=np.hypot(*np.gradient(z,PX,PX))
def main():
    citypolys={}; citymeta={}
    landpoly=unary_union([shape(f['geometry']) for f in json.load(open(os.path.join(INTERIM,'land_smooth.geojson'),encoding='utf-8'))['features']])
    for key,c in CITIES.items():
        p,meta=urban_polygon(c)
        if p is None: print('FAILED city',key); continue
        citypolys[key]=p; citymeta[key]=meta
        print(key,meta)
    # districts / parcels / dead ends
    feats=[]
    for key,p in citypolys.items():
        feats.append(dict(type='Feature',properties=dict(layer='urban_area',city=CITIES[key]['name'],id=key,area_km2=round(p.area/1e6,2)),geometry=mapping(p)))
        for nm,dp in district_polys(p,CITIES[key]['seeds']):
            feats.append(dict(type='Feature',properties=dict(layer='urban_district',city=CITIES[key]['name'],name=nm,area_km2=round(dp.area/1e6,2)),geometry=mapping(dp)))
        for kind,b in blocks_for(key,p):
            feats.append(dict(type='Feature',properties=dict(layer='urban_parcel',city=CITIES[key]['name'],kind=kind,area_km2=round(b.area/1e6,3)),geometry=mapping(b)))
        if key=='las_venturas':
            # resort/parking parcels along the single Strip axis, clipped to urban area and land
            for j,yy in enumerate(np.arange(10800,15800,520)):
                q=box(E0+22250,N0+yy,E0+23800,N0+yy+440).intersection(p).intersection(landpoly)
                if q.area>0.02e6:
                    feats.append(dict(type='Feature',properties=dict(layer='urban_parcel',city='Las Venturas',kind='resort_parking_parcel',area_km2=round(q.area/1e6,3)),geometry=mapping(q)))
        if key=='los_santos':
            q=box(E0+9000,N0+700,E0+17600,N0+4300).intersection(p).intersection(landpoly)
            if q.area>0.1e6:
                feats.append(dict(type='Feature',properties=dict(layer='urban_parcel',city='Los Santos',kind='port_industrial_zone',area_km2=round(q.area/1e6,3)),geometry=mapping(q)))
        if key=='san_fierro':
            for pt,sl in dead_ends(key,p):
                feats.append(dict(type='Feature',properties=dict(layer='steep_dead_end',city='San Fierro',slope_deg=round(math.degrees(math.atan(sl)),1)),geometry=mapping(pt)))
    # GeoJSON for map
    fc=dict(type='FeatureCollection',name='urban',crs=dict(type='name',properties=dict(name='urn:ogc:def:crs:EPSG::3310')),features=feats)
    with open(os.path.join(OUT,'urban.geojson'),'w',encoding='utf-8') as f: json.dump(fc,f,ensure_ascii=False,separators=(',',':'))
    # GDML/GML XML
    GML='http://www.opengis.net/gml/3.2'; URB='urn:sahd:urban:1.0'
    ET.register_namespace('gml',GML); ET.register_namespace('urban',URB)
    root=ET.Element('{%s}FeatureCollection'%GML,{'{%s}id'%GML:'urban'})
    for f in feats:
        pr=f['properties']; g=f['geometry']; fm=ET.SubElement(root,'{%s}featureMember'%GML)
        feat=ET.SubElement(fm,'{%s}Feature'%GML,{'{%s}id'%GML:pr.get('id') or pr.get('city','x')+'_'+str(len(list(root)))})
        ET.SubElement(feat,'{%s}name'%GML).text=str(pr.get('name') or pr.get('city'))
        for k,v in pr.items():
            e=ET.SubElement(feat,'{%s}%s'%(URB,k)); e.text=str(v)
        if g['type']=='Point':
            geom=ET.SubElement(feat,'{%s}Point'%GML,{'srsName':'EPSG:3310'})
            ET.SubElement(geom,'{%s}pos'%GML).text=f"{g['coordinates'][0]:.2f} {g['coordinates'][1]:.2f}"
        else:
            polys=[g] if g['type']=='Polygon' else g['coordinates']
            geom=ET.SubElement(feat,'{%s}MultiPolygon'%GML,{'srsName':'EPSG:3310'})
            for poly in polys:
                pm=ET.SubElement(geom,'{%s}Polygon'%GML)
                rings=poly['coordinates'] if isinstance(poly,dict) else poly
                for i,ring in enumerate(rings):
                    tag='exterior' if i==0 else 'interior'
                    ex=ET.SubElement(pm,'{%s}%s'%(GML,tag)); lr=ET.SubElement(ex,'{%s}LinearRing'%GML)
                    ET.SubElement(lr,'{%s}posList'%GML).text=' '.join(f'{x:.2f} {y:.2f}' for x,y in ring)
    tree=ET.ElementTree(root)
    tree.write(os.path.join(OUT,'urban.gdml'),encoding='utf-8',xml_declaration=True)
    # validate XML
    ET.parse(os.path.join(OUT,'urban.gdml'))
    stats=dict(cities={k:dict(name=CITIES[k]['name'],area_km2=round(p.area/1e6,2),target_km2=CITIES[k]['target'],
        sa_baseline_km2={'san_fierro':1.54,'las_venturas':2.23,'los_santos':2.50}[k],
        enlargement=round((p.area/1e6)/{'san_fierro':1.54,'las_venturas':2.23,'los_santos':2.50}[k],2),
        meta=citymeta[k]) for k,p in citypolys.items()},
        features=len(feats),districts=sum(1 for f in feats if f['properties']['layer']=='urban_district'),
        parcels=sum(1 for f in feats if f['properties']['layer']=='urban_parcel'),
        steep_dead_ends=sum(1 for f in feats if f['properties']['layer']=='steep_dead_end'))
    json.dump(stats,open(os.path.join(VAL,'stage3_stats.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
    print(json.dumps(stats,ensure_ascii=False,indent=2))
if __name__=='__main__': main()

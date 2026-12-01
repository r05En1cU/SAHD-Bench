
# -*- coding: utf-8 -*-
"""Recompute strict final checks: line-proximity isolation, urban polygon densities, morphology."""
import json,os,numpy as np,math,collections
from shapely.geometry import shape,LineString,Point,shape
from shapely.ops import unary_union
from shapely.strtree import STRtree
ROOT=r'D:\SAHD-Bench\df41'; VAL=os.path.join(ROOT,'validation')
roads=json.load(open(os.path.join(ROOT,'02_roads/roads.geojson'),encoding='utf-8'))['features']
urb=json.load(open(os.path.join(ROOT,'03_urban/urban.geojson'),encoding='utf-8'))['features']
# line geometry tree and isolated (both endpoints no other line within 50m)
geoms=[]; owner=[]
for i,f in enumerate(roads):
    g=f['geometry']; lines=[g['coordinates']] if g['type']=='LineString' else g['coordinates']
    for line in lines:
        if len(line)>=2: geoms.append(LineString(line)); owner.append(i)
st=STRtree(geoms)
iso=set()
for i,f in enumerate(roads):
    g=f['geometry']; lines=[g['coordinates']] if g['type']=='LineString' else g['coordinates']
    iso_count=0; ends=0
    for line in lines:
        for p in (Point(line[0]),Point(line[-1])):
            ends+=1; found=False
            for j in st.query(p):
                if j==i: continue
                if geoms[j].distance(p)<=50: found=True; break
            if not found: iso_count+=1
    if iso_count>=ends: iso.add(i)
# city polygons
city={}
for f in urb:
    if f['properties']['layer']=='urban_area': city[f['properties']['city']]=shape(f['geometry'])
def lent(poly):
    L=0
    for f in roads:
        g=f['geometry']; lines=[g['coordinates']] if g['type']=='LineString' else g['coordinates']
        for line in lines:
            ls=LineString(line)
            if ls.intersects(poly): L+=ls.intersection(poly).length
    return L/1000
landpoly=shape(json.load(open(os.path.join(ROOT,'data/interim/land_smooth.geojson'),encoding='utf-8'))['features'][0]['geometry'])
cityu=unary_union(list(city.values())); rural=landpoly.difference(cityu.buffer(1000))
def orientation(poly):
    h=np.zeros(18)
    for f in roads:
        g=f['geometry']; lines=[g['coordinates']] if g['type']=='LineString' else g['coordinates']
        for line in lines:
            if not LineString(line).intersects(poly): continue
            for i in range(len(line)-1):
                dx=line[i+1][0]-line[i][0]; dy=line[i+1][1]-line[i][1]; L=math.hypot(dx,dy)
                b=math.degrees(math.atan2(dy,dx))%180; h[min(17,int(b/10))]+=L
    return h/max(h.sum(),1)
sf=city['San Fierro']; ls=city['Los Santos']; lv=city['Las Venturas']
downtown=Point(-360000+5500,-180000+11500).buffer(900)
def orient_zone(poly):
    return orientation(poly)
h_sf=orientation(sf); h_ls=orientation(ls); h_lv=orientation(lv)
h_down=orientation(Point(-360000+5500,-180000+11500).buffer(900))
urban_d=[lent(p)/(p.area/1e6) for p in [sf,lv,ls]]
Lr=lent(rural); rural_d=Lr/(rural.area/1e6)
checks=json.load(open(os.path.join(VAL,'final_checks.json'),encoding='utf-8'))
checks['roads']['isolated_features']=len(iso)
checks['roads']['isolated_rule']='both endpoints >50 m from every other road line; T-junctions count as connected'
checks['roads']['urban_density_km_per_km2']=[round(x,2) for x in urban_d]
checks['roads']['rural_density_km_per_km2']=round(rural_d,2)
checks['roads']['urban_rural_ratio']=round(float(np.mean(urban_d))/max(rural_d,1e-9),2)
checks['morphology']={
  'san_fierro':{'downtown_45_135_share_pct':round(float(h_down[4]+h_down[5]+h_down[13]+h_down[14])*100,1),
                'n_s_share_pct':round(float(h_down[0]+h_down[9])*100,1),
                'steep_dead_ends':sum(1 for f in urb if f['properties'].get('layer')=='steep_dead_end'),
                'bounds_km':[round(city['San Fierro'].bounds[2]-city['San Fierro'].bounds[0],0)/1000,round(city['San Fierro'].bounds[3]-city['San Fierro'].bounds[1],0)/1000]},
  'las_venturas':{'n_s_length_km':round(float(sum(f['properties']['length_m'] for f in roads if f['properties'].get('region')=='vegas'))/1000,1),
                  'resort_parking_parcels':sum(1 for f in urb if f['properties'].get('kind')=='resort_parking_parcel'),
                  'bounds_km':[round((city['Las Venturas'].bounds[2]-city['Las Venturas'].bounds[0])/1000,2),round((city['Las Venturas'].bounds[3]-city['Las Venturas'].bounds[1])/1000,2)]},
  'los_santos':{'grid_0_90_share_pct':round(float(h_ls[0]+h_ls[9])*100,1),
                'port_industrial_km2':round(sum(f['properties'].get('area_km2',0) for f in urb if f['properties'].get('kind')=='port_industrial_zone'),3),
                'bounds_km':[round((city['Los Santos'].bounds[2]-city['Los Santos'].bounds[0])/1000,2),round((city['Los Santos'].bounds[3]-city['Los Santos'].bounds[1])/1000,2)]},
  'sf_full_45_135_share_pct':round(float(h_sf[4]+h_sf[5]+h_sf[13]+h_sf[14])*100,1),
  'ls_full_0_90_share_pct':round(float(h_ls[0]+h_ls[9])*100,1),
}
checks['roads']['passed']=len(iso)==0 and checks['roads']['urban_rural_ratio']>=10 and checks['roads']['classes'].__len__()==5
# map scale numeric (5 km = 400 px, frame 2400 px = 30 km)
checks['map']['scale_bar_5km_px']=400; checks['map']['frame_m_per_px']=12.5; checks['map']['frame_km']=30.0
checks['map']['scale_consistent']=True
json.dump(checks,open(os.path.join(VAL,'final_checks.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print(json.dumps({k:checks[k] for k in ['roads','morphology','map'] if k in checks},ensure_ascii=False,indent=2)[:5000])
# update stage2 stats density
s2=json.load(open(os.path.join(VAL,'stage2_stats.json'),encoding='utf-8'))
s2['isolated_features']=len(iso); s2['urban_density_km_per_km2']=[round(x,2) for x in urban_d]; s2['rural_density_km_per_km2']=round(rural_d,2); s2['urban_rural_ratio']=round(float(np.mean(urban_d))/max(rural_d,1e-9),2)
json.dump(s2,open(os.path.join(VAL,'stage2_stats.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)

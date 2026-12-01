p=r'D:\SAHD-Bench\df41\scripts\build_urban.py'
s=open(p,encoding='utf-8').read()
# weight by 1990 density
s=s.replace("for f in roads:\n    g=f['geometry']; lines=[g['coordinates']] if g['type']=='LineString' else g['coordinates']\n    for line in lines:",
            "for f in roads:\n    wgt=1.0+min(float(f['properties'].get('density_1990',0))/8000.0,1.5)*1.5\n    g=f['geometry']; lines=[g['coordinates']] if g['type']=='LineString' else g['coordinates']\n    for line in lines:")
s=s.replace("if 0<=r<GH and 0<=c<GW: dens[r,c]+=d/max(n,1)","if 0<=r<GH and 0<=c<GW: dens[r,c]+=wgt*d/max(n,1)")
# SF anchor and seeds
s=s.replace("'san_fierro':dict(name='San Fierro',anchor=(4500,14000),target=4.6,radius=6500,\n   seeds=[('Peninsula',4300,13300),('North Shore',4800,15200),('East Bay',7600,14300),('South Bay',4200,11200),('Marin',3200,17200)]),",
            "'san_fierro':dict(name='San Fierro',anchor=(5000,12000),target=4.6,radius=6000,\n   seeds=[('Peninsula',4700,11400),('North Shore',5100,12900),('East Bay',7700,11600),('South Bay',4500,9600),('Marin',3600,14500)]),")
# add extra parcels after blocks loop per city: replace loop body add after for kind,b in blocks_for
old="""        for kind,b in blocks_for(key,p):
            feats.append(dict(type='Feature',properties=dict(layer='urban_parcel',city=CITIES[key]['name'],kind=kind,area_km2=round(b.area/1e6,3)),geometry=mapping(b)))"""
new="""        for kind,b in blocks_for(key,p):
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
                feats.append(dict(type='Feature',properties=dict(layer='urban_parcel',city='Los Santos',kind='port_industrial_zone',area_km2=round(q.area/1e6,3)),geometry=mapping(q)))"""
assert old in s
s=s.replace(old,new)
open(p,'w',encoding='utf-8').write(s)
print('patched urban v2')

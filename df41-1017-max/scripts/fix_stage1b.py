p=r'D:\SAHD-Bench\df41\scripts\finalize_stage1.py'
s=open(p,encoding='utf-8').read()
# import MultiPoint
s=s.replace("from shapely.geometry import shape, mapping, LineString, Polygon, Point, MultiLineString, box",
            "from shapely.geometry import shape, mapping, LineString, Polygon, Point, MultiLineString, MultiPoint, box")
# replace delta polygon block
old="""    if polys:
        p=unary_union(polys).buffer(80)
        zbox=box(E0+3000,N0+15800,E0+15000,N0+21400)
        p=p.intersection(zbox)
        if p.is_empty:
            p=unary_union(polys).convex_hull.intersection(zbox)
        p=p.simplify(30)
        feats.append(dict(type='Feature',properties=dict(layer='coast_feature',feature='delta',id='CF04',
            area_km2=round(p.area/1e6,2),water_fraction=round(float(water[r0:r1,c0:c1].mean()),2),
            note='bay-head Sacramento-San Joaquin style tidal delta'),geometry=mapping(p)))"""
new="""    yy,xx=np.nonzero(m)
    if len(xx)>100:
        pts=[(E0+(c+0.5)*PX,N0+(r+0.5)*PX) for r,c in zip(yy,xx)]
        p=MultiPoint(pts).convex_hull.buffer(100).simplify(30)
        zbox=box(E0+3000,N0+15800,E0+15000,N0+21400)
        p=p.intersection(zbox)
        feats.append(dict(type='Feature',properties=dict(layer='coast_feature',feature='delta',id='CF04',
            area_km2=round(p.area/1e6,2),water_fraction=round(float(water[r0:r1,c0:c1].mean()),2),
            note='bay-head Sacramento-San Joaquin style tidal delta'),geometry=mapping(p)))"""
assert old in s
s=s.replace(old,new)
# filter old derived layers
s=s.replace("feats=[f for f in terr['features'] if f['properties'].get('layer')!='coastal_cliff']",
            "feats=[f for f in terr['features'] if f['properties'].get('layer') not in ('coastal_cliff','coastline','coast_feature')]")
s=s.replace("hyd_feats=[f for f in hyd['features']]+stems",
            "hyd_feats=[f for f in hyd['features'] if f['properties'].get('layer') not in ('river_main',)]+stems")
# fix stats hyd_feats
s=s.replace("round(sum(f['properties']['length_m'] for f in hyd if f['properties'].get('layer')=='river')/1000,1)",
            "round(sum(f['properties']['length_m'] for f in hyd_feats if f['properties'].get('layer')=='river')/1000,1)")
open(p,'w',encoding='utf-8').write(s)
print('patched')

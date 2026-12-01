p=r'D:\SAHD-Bench\df41\scripts\build_map.py'
s=open(p,encoding='utf-8').read()
old="""def geom_path(geom):
    if geom['type']=='Polygon': return ring_path(geom['coordinates'][0])
    if geom['type']=='MultiPolygon': return ''.join(ring_path(p[0]) for p in geom['coordinates'])
    return ''"""
new="""def geom_path(geom):
    if geom['type']=='Polygon': return ''.join(ring_path(ring) for ring in geom['coordinates'])
    if geom['type']=='MultiPolygon':
        return ''.join(ring_path(ring) for poly in geom['coordinates'] for ring in poly)
    return ''"""
assert old in s
s=s.replace(old,new)
s=s.replace("font-family:serif;font-size:46px;font-weight:700;letter-spacing:5px","font-family:serif;font-size:40px;font-weight:700;letter-spacing:3px")
open(p,'w',encoding='utf-8').write(s)
print('patched holes')

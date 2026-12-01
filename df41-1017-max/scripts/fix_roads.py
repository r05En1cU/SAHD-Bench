p=r'D:\SAHD-Bench\df41\scripts\build_roads.py'
s=open(p,encoding='utf-8').read()
helper='''def line_parts(geom):
    if geom is None or geom.is_empty: return []
    if geom.geom_type=='LineString': return [geom]
    if hasattr(geom,'geoms'):
        out=[]
        for gg in geom.geoms: out+=line_parts(gg)
        return out
    return []

def transform_patch'''
s=s.replace('def transform_patch',helper,1)
s=s.replace("geoms=list(ls.geoms) if ls.geom_type=='MultiLineString' else [ls]\n                    for g in geoms:","for g in line_parts(ls):")
s=s.replace("parts=list(cg.geoms) if cg.geom_type=='MultiLineString' else [cg]\n                        for part in parts:","for part in line_parts(cg):")
open(p,'w',encoding='utf-8').write(s)
print('patched')

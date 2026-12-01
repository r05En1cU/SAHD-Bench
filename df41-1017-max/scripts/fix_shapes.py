p=r'D:\SAHD-Bench\df41\scripts\build_roads.py'
s=open(p,encoding='utf-8').read()
old="""                lon=parse_coord(line[lo:lo+10]); lat=parse_coord(line[la:la+9])
                if lon is None or lat is None: break
                pts.append((lon,lat))"""
new="""                lon=parse_coord(line[lo:lo+10]); lat=parse_coord(line[la:la+9])
                if lon is None or lat is None: break
                if lon==0.0 and lat==0.0: break   # TIGER zero padding for unused shape-point slots
                if abs(lon)>180 or abs(lat)>90: break
                pts.append((lon,lat))"""
assert old in s
s=s.replace(old,new)
open(p,'w',encoding='utf-8').write(s)
print('patched shape padding')

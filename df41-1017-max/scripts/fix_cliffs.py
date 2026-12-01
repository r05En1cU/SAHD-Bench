p=r'D:\SAHD-Bench\df41\scripts\finalize_stage1.py'
s=open(p,encoding='utf-8').read()
old="""            if len(seg)>=12:
                ls=LineString(seg)
                if ls.length>=500:
                    cliff_feats.append(dict(type='Feature',properties=dict(
                        layer='coastal_cliff',id=f"CL{len(cliff_feats)+1:02d}",length_m=round(ls.length,1),
                        mean_slope_deg=round(math.degrees(math.atan(float(np.mean([slope[cell_of(x,y)] for x,y in seg[:max(2,len(seg)//2)] ])))),1),
                        coast=kind),geometry=mapping(ls.simplify(20))))"""
new="""            if len(seg)>=12:
                ls=LineString(seg).simplify(20)
                if ls.length>=500:
                    import math as _m
                    from shapely.ops import substring
                    n=max(1,int(_m.ceil(ls.length/5000.0)))
                    for k in range(n):
                        sub=substring(ls, k*ls.length/n, (k+1)*ls.length/n)
                        if sub.length<500: continue
                        cliff_feats.append(dict(type='Feature',properties=dict(
                            layer='coastal_cliff',id=f"CL{len(cliff_feats)+1:02d}",length_m=round(sub.length,1),
                            mean_slope_deg=round(math.degrees(math.atan(float(np.mean([slope[cell_of(x,y)] for x,y in seg[:max(2,len(seg)//2)] ])))),1),
                            coast=kind),geometry=mapping(sub)))"""
assert old in s
s=s.replace(old,new)
open(p,'w',encoding='utf-8').write(s)
print('patched cliffs')

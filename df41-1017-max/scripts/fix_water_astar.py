p=r'D:\SAHD-Bench\df41\scripts\roads_final2.py'
s=open(p,encoding='utf-8').read()
old="""        for dr,dc,dist in COFFS:
            rr,cc=r+dr,c+dc
            if not(0<=rr<CH and 0<=cc<CW) or wc[rr,cc]>0.55: continue
            nb=rr*CW+cc; dz=abs(float(zc[rr,cc])-gz); grade=dz/(dist*CPX)
            step=dist*CPX*(1+80*min(grade,1.5)**2+8*min(gs,1.5)**2)"""
new="""        for dr,dc,dist in COFFS:
            rr,cc=r+dr,c+dc
            if not(0<=rr<CH and 0<=cc<CW): continue
            nb=rr*CW+cc; dz=abs(float(zc[rr,cc])-gz); grade=dz/(dist*CPX)
            water_cost=60.0 if wc[rr,cc]>0.55 else 1.0
            step=dist*CPX*water_cost*(1+80*min(grade,1.5)**2+8*min(gs,1.5)**2)"""
assert old in s
s=s.replace(old,new)
s=s.replace("path=astar(a,b)","path=astar(a,b,maxiter=200000)")
open(p,'w',encoding='utf-8').write(s)
print('patched water crossing')

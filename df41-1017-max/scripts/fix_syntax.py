p=r'D:\SAHD-Bench\df41\scripts\postprocess_roads.py'
s=open(p,encoding='utf-8').read()
s=s.replace("LineString([tuple(P[idxs[j]]),tuple(P[idxs[j+1]]])).length","LineString([tuple(P[idxs[j]]),tuple(P[idxs[j+1]])]).length")
open(p,'w',encoding='utf-8').write(s)
print('fixed')

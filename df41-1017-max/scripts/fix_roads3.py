p=r'D:\SAHD-Bench\df41\scripts\build_roads.py'
s=open(p,encoding='utf-8').read()
s=s.replace("from lib_terrain import PX as _PX,W as _W,H as _H","from lib_terrain import PX as _PX,W as _W,H as _H")
s=s.replace("ROOT=r'D:\\SAHD-Bench\\df41'","W=_W; H=_H; PX=_PX\nROOT=r'D:\\SAHD-Bench\\df41'",1)
open(p,'w',encoding='utf-8').write(s)
print('fixed names')

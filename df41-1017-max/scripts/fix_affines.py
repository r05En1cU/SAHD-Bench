import re
# vectorize_hydro
p=r'D:\SAHD-Bench\df41\scripts\vectorize_hydro.py'
s=open(p,encoding='utf-8').read()
s=s.replace("import rasterio.features","import rasterio.features\nfrom rasterio.transform import Affine")
s=s.replace("transform=rasterio.transform.from_origin(E0, N0+H*PX, PX, PX)","transform=Affine(PX,0,E0,0,PX,N0)")
open(p,'w',encoding='utf-8').write(s)
# finalize_stage1
p=r'D:\SAHD-Bench\df41\scripts\finalize_stage1.py'
s=open(p,encoding='utf-8').read()
s=s.replace("from rasterio.transform import from_origin","from rasterio.transform import Affine")
s=s.replace("transform=from_origin(E0,N0+H*PX,PX,PX)","transform=Affine(PX,0,E0,0,PX,N0)")
open(p,'w',encoding='utf-8').write(s)
# build_urban
p=r'D:\SAHD-Bench\df41\scripts\build_urban.py'
s=open(p,encoding='utf-8').read()
s=s.replace("from rasterio.transform import from_origin","from rasterio.transform import Affine, from_origin")
s=s.replace("transform=from_origin(E0,N0+H*PX,PX,PX)","transform=Affine(PX,0,E0,0,PX,N0)")
s=s.replace("from_origin(E0,N0+GH*BIN,BIN,BIN)","Affine(BIN,0,E0,0,BIN,N0)")
open(p,'w',encoding='utf-8').write(s)
print('patched affines')

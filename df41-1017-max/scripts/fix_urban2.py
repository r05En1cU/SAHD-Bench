p=r'D:\SAHD-Bench\df41\scripts\build_urban.py'
s=open(p,encoding='utf-8').read()
s=s.replace("    ax,ay=c['anchor']; R=c['radius']; target=c['target']\n    yy,xx=np.mgrid[0:GH,0:GW]\n    x=E0+(xx+0.5)*BIN; y=N0+(yy+0.5)*BIN\n    dist=np.hypot(x-ax,y-ay)",
            "    ax,ay=c['anchor']; R=c['radius']; target=c['target']\n    AX=E0+ax; AY=N0+ay\n    yy,xx=np.mgrid[0:GH,0:GW]\n    x=E0+(xx+0.5)*BIN; y=N0+(yy+0.5)*BIN\n    dist=np.hypot(x-AX,y-AY)")
s=s.replace("            if math.hypot(cx-ax,cy-ay)<R and mm.sum()*BIN*BIN/1e6>0.05:","            if math.hypot(cx-AX,cy-AY)<R and mm.sum()*BIN*BIN/1e6>0.05:")
s=s.replace("    for i,(nm,sx,sy) in enumerate(seeds):\n        d=np.hypot(x-sx,y-sy); m=d<bestd; besti[m]=i; bestd[m]=d[m]",
            "    for i,(nm,sx,sy) in enumerate(seeds):\n        d=np.hypot(x-(E0+sx),y-(N0+sy)); m=d<bestd; besti[m]=i; bestd[m]=d[m]")
open(p,'w',encoding='utf-8').write(s)
print('patched urban coords')

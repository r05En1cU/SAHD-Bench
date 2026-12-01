p=r'D:\SAHD-Bench\df41\scripts\build_urban.py'
s=open(p,encoding='utf-8').read()
s=s.replace("roads=json.load(open(os.path.join(ROOT,'02_roads','roads_city.geojson'),encoding='utf-8'))['features']",
            "roads=json.load(open(os.path.join(ROOT,'02_roads','roads.geojson'),encoding='utf-8'))['features']")
s=s.replace("    yy,xx=np.mgrid[0:GH,0:GW]; x=E0+(xx+0.5)*BIN; y=N0+(yy+0.5)*BIN\n    inside=np.array([citypoly.contains(Point(float(x[r,c]),float(y[r,c]))) for r in range(0,GH,2) for c in range(0,GW,2)]).reshape(GH//2,GW//2)\n    # assign full res cells to nearest seed",
            "    yy,xx=np.mgrid[0:GH,0:GW]; x=E0+(xx+0.5)*BIN; y=N0+(yy+0.5)*BIN\n    # assign full res cells to nearest seed")
s=s.replace("        gy,gx=np.gradient(z,PX,PX); sl=math.hypot(gx[r,c],gy[r,c])\n        if sl>0.08: out.append((Point(x,y),sl))",
            "        if SLOPE[r,c]>0.08: out.append((Point(x,y),SLOPE[r,c]))")
s=s.replace("def main():\n    citypolys={}; citymeta={}",
            "SLOPE=np.hypot(*np.gradient(z,PX,PX))\ndef main():\n    citypolys={}; citymeta={}")
open(p,'w',encoding='utf-8').write(s)
print('patched urban')

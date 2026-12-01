p=r'D:\SAHD-Bench\df41\scripts\postprocess_roads.py'
s=open(p,encoding='utf-8').read()
s=s.replace("def land_area_circle(cx,cy,r):\n    c0=int((cx-r-E0)//PX); c1=int((cx+r-E0)//PX); r0=int((cy-r-N0)//PX); r1=int((cy+r-N0)//PX)",
            "def land_area_circle(cx,cy,r):\n    CX=E0+cx; CY=N0+cy\n    c0=int((CX-r-E0)//PX); c1=int((CX+r-E0)//PX); r0=int((CY-r-N0)//PX); r1=int((CY+r-N0)//PX)")
s=s.replace("m=(~water[r0:r1,c0:c1])&((X-cx)**2+(Y-cy)**2<=r*r)","m=(~water[r0:r1,c0:c1])&((X-CX)**2+(Y-CY)**2<=r*r)")
s=s.replace("def road_len_circle(cx,cy,r):\n    circle=Point(cx,cy).buffer(r); L=0.0",
            "def road_len_circle(cx,cy,r):\n    CX=E0+cx; CY=N0+cy\n    circle=Point(CX,CY).buffer(r); L=0.0")
s=s.replace("if ls.distance(Point(cx,cy))<=r: L+=ls.intersection(circle).length","if ls.distance(Point(CX,CY))<=r: L+=ls.intersection(circle).length")
open(p,'w',encoding='utf-8').write(s)
print('fixed centers')

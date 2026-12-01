
# -*- coding: utf-8 -*-
"""Roads final v2: coarse-grid A* corridors + connectivity + densities."""
import numpy as np, os, sys, json, math, heapq
from collections import Counter, defaultdict
from shapely.geometry import LineString, Point, mapping
from shapely.ops import unary_union
from shapely.strtree import STRtree
from scipy.spatial import cKDTree
sys.path.insert(0,r'D:\SAHD-Bench\df41\scripts')
from lib_terrain import PX,W,H,E0,N0,INTERIM
ROOT=r'D:\SAHD-Bench\df41'; OUT=os.path.join(ROOT,'02_roads'); VAL=os.path.join(ROOT,'validation')
z=np.load(os.path.join(INTERIM,'terrain_smooth.npy')).astype(float)
water=np.load(os.path.join(INTERIM,'water_smooth.npy')).astype(bool)
CPX=50.0; CW=int(W*PX/CPX); CH=int(H*PX/CPX)
# coarse fields
zc=np.zeros((CH,CW),np.float32); wc=np.zeros((CH,CW),np.float32)
for r in range(CH):
    r0=int(r*CPX/PX); r1=min(H,int((r+1)*CPX/PX))
    for c in range(CW):
        c0=int(c*CPX/PX); c1=min(W,int((c+1)*CPX/PX))
        zc[r,c]=z[r0:r1,c0:c1].mean(); wc[r,c]=water[r0:r1,c0:c1].mean()
gy,gx=np.gradient(zc,CPX,CPX); sc=np.hypot(gx,gy)
COFFS=[(-1,-1,1.414),(-1,0,1),(-1,1,1.414),(0,-1,1),(0,1,1),(1,-1,1.414),(1,0,1),(1,1,1.414)]
def cxy(r,c): return (E0+(c+0.5)*CPX,N0+(r+0.5)*CPX)
def ccell(x,y): return max(0,min(CH-1,int((y-N0)//CPX))),max(0,min(CW-1,int((x-E0)//CPX)))
def near_land(x,y):
    r,c=ccell(x,y)
    best=None; bd=1e9
    for rr in range(max(0,r-25),min(CH,r+26)):
        for cc2 in range(max(0,c-25),min(CW,c+26)):
            if wc[rr,cc2]<0.25:
                d=(rr-r)**2+(cc2-c)**2
                if d<bd: bd=d; best=(rr,cc2)
    return best or (r,c)
def astar(start,goal,maxiter=40000):
    h0=math.hypot(start[0]-goal[0],start[1]-goal[1])*CPX
    openh=[(h0,0.0,start[0]*CW+start[1])]; g={start[0]*CW+start[1]:0.0}; came={}
    while openh:
        f,gc,cur=heapq.heappop(openh)
        if gc!=g.get(cur): continue
        if cur==goal[0]*CW+goal[1]:
            path=[]; u=cur
            while u in came: path.append(divmod(u,CW)); u=came[u]
            path.append(start); return path[::-1]
        r,c=divmod(cur,CW); gz=float(zc[r,c]); gs=float(sc[r,c])
        for dr,dc,dist in COFFS:
            rr,cc=r+dr,c+dc
            if not(0<=rr<CH and 0<=cc<CW): continue
            nb=rr*CW+cc; dz=abs(float(zc[rr,cc])-gz); grade=dz/(dist*CPX)
            water_cost=60.0 if wc[rr,cc]>0.55 else 1.0
            step=dist*CPX*water_cost*(1+80*min(grade,1.5)**2+8*min(gs,1.5)**2)
            ng=g.get(cur,0)+step
            if ng<g.get(nb,1e18):
                g[nb]=ng; came[nb]=cur
                hr=math.hypot(rr-goal[0],cc-goal[1])*CPX
                heapq.heappush(openh,(ng+hr,ng,nb))
        if len(g)>maxiter: break
    return None
def smooth(coords,simplify=10):
    if len(coords)<3: return LineString(coords).simplify(simplify)
    for _ in range(2):
        nn=[coords[0]]
        for i in range(len(coords)-1):
            p,q=coords[i],coords[i+1]
            nn.append((.75*p[0]+.25*q[0],.75*p[1]+.25*q[1])); nn.append((.25*p[0]+.75*q[0],.25*p[1]+.75*q[1]))
        nn.append(coords[-1]); coords=nn
    return LineString(coords).simplify(simplify,preserve_topology=True)
def sample_z(x,y):
    c=int((x-E0)//PX); r=int((y-N0)//PX); c=max(0,min(W-1,c)); r=max(0,min(H-1,r))
    return float(z[r,c]),bool(water[r,c])
def grade_treat(ls,klass):
    coords=list(ls.coords); maxg=0; bridge=False
    for i in range(len(coords)-1):
        x0,y0=coords[i]; x1,y1=coords[i+1]; d=math.hypot(x1-x0,y1-y0)
        if d<1: continue
        z0,w0=sample_z(x0,y0); z1,w1=sample_z(x1,y1)
        if w0 or w1: bridge=True
        maxg=max(maxg,abs(z1-z0)/d)
    if bridge: tr='bridge'
    elif klass in ('Interstate','US Highway','State Route'):
        tr='tunnel' if maxg>0.12 else ('cut_and_fill' if maxg>0.08 else 'at_grade')
    elif klass=='Local': tr='steep_street' if maxg>0.08 else 'at_grade'
    else: tr='cut_and_fill' if maxg>0.08 else 'at_grade'
    return round(maxg*100,2),tr,bridge

def uf_components(feats,tol=60):
    pts=[]; fep=[]
    for i,f in enumerate(feats):
        g=f['geometry']; lines=[g['coordinates']] if g['type']=='LineString' else g['coordinates']
        idxs=[]
        for line in lines:
            idxs.append(len(pts)); pts.append(line[0]); idxs.append(len(pts)); pts.append(line[-1])
        fep.append(idxs)
    P=np.array(pts); n=len(P)
    parent=list(range(n))
    def find(a):
        while parent[a]!=a: parent[a]=parent[parent[a]]; a=parent[a]
        return a
    def union(a,b):
        ra,rb=find(a),find(b)
        if ra!=rb: parent[rb]=ra
    tree=cKDTree(P); pairs=tree.query_pairs(tol)
    for a,b in pairs: union(a,b)
    edges=[]
    for i,f in enumerate(feats):
        idxs=fep[i]
        for j in range(0,len(idxs),2):
            a=find(idxs[j]); b=find(idxs[j+1]); w=LineString([tuple(P[idxs[j]]),tuple(P[idxs[j+1]])]).length
            edges.append((a,b,w,i))
    return edges,find,P

def main():
    feats=json.load(open(os.path.join(OUT,'roads_city.geojson'),encoding='utf-8'))['features']
    print('city',len(feats))
    # endpoint kdtree for portals; prefer arterial nodes
    pts=[]; allpts=[]
    for f in feats:
        g=f['geometry']; lines=[g['coordinates']] if g['type']=='LineString' else g['coordinates']
        for line in lines:
            allpts += [line[0],line[-1]]
            if f['properties']['class'] in ('Interstate','US Highway','State Route','County Road'):
                pts += [line[0],line[-1]]
    P=np.array(pts); tree=cKDTree(P)
    AP=np.array(allpts); atree=cKDTree(AP)
    corridors=[
      dict(name='San Andreas Freeway',route='I-5',klass='Interstate',lanes=4,ta=(6000,11500),tb=(13000,7000)),
      dict(name='Las Venturas Highway',route='I-15',klass='Interstate',lanes=4,ta=(16000,7000),tb=(20000,11000)),
      dict(name='Harry Gold Parkway',route='US-95',klass='US Highway',lanes=2,ta=(14000,16000),tb=(20000,14500)),
    ]
    for c in corridors:
        ta=(E0+c['ta'][0],N0+c['ta'][1]); tb=(E0+c['tb'][0],N0+c['tb'][1])
        d0,i0=tree.query(ta); d1,i1=tree.query(tb)
        if d0>3000: _,i0=atree.query(ta)
        if d1>3000: _,i1=atree.query(tb)
        pt0=tuple(float(v) for v in P[i0]); pt1=tuple(float(v) for v in P[i1])
        a=near_land(*pt0); b=near_land(*pt1)
        print('corridor',c['name'],'cells',a,b)
        path=astar(a,b,maxiter=200000)
        if path is None: print('A* fail'); continue
        coords=[cxy(r,cc) for r,cc in path]
        # ensure endpoints portal
        if math.hypot(pt0[0]-coords[0][0],pt0[1]-coords[0][1])>10: coords=[pt0]+coords
        if math.hypot(pt1[0]-coords[-1][0],pt1[1]-coords[-1][1])>10: coords=coords+[pt1]
        ls=smooth(coords,8)
        maxg,tr,br=grade_treat(ls,c['klass'])
        feats.append(dict(type='Feature',properties=dict(layer='road',region='intercity',county='intercity',**{'class':c['klass']},class_rank={'Interstate':1,'US Highway':2}[c['klass']],
            route=c['route'],name_1992=c['name'],cfcc='',density_1990=0,lanes=c['lanes'],length_m=round(ls.length,1),
            source='DEM least-cost 1992 alignment',max_grade_pct=maxg,treatment=tr,bridge=br,connectivity_role='intercity'),geometry=mapping(ls)))
        print(' ',c['name'],'km',round(ls.length/1000,2),'grade',maxg,tr)
    for f in feats:
        if 'max_grade_pct' not in f['properties']:
            g=f['geometry']; ls=LineString(g['coordinates']) if g['type']=='LineString' else unary_union([LineString(l) for l in g['coordinates']])
            mg,tr,br=grade_treat(ls,f['properties']['class'])
            f['properties']['max_grade_pct']=mg; f['properties']['treatment']=tr; f['properties']['bridge']=br
    # remove isolated stubs (both endpoints no other line within 50m)
    geoms=[]; fidx=[]
    for i,f in enumerate(feats):
        g=f['geometry']; lines=[g['coordinates']] if g['type']=='LineString' else g['coordinates']
        for line in lines:
            if len(line)>=2: geoms.append(LineString(line)); fidx.append(i)
    st=STRtree(geoms); keep=[]
    for i,f in enumerate(feats):
        g=f['geometry']; lines=[g['coordinates']] if g['type']=='LineString' else g['coordinates']
        iso=0
        for line in lines:
            for p in (Point(line[0]),Point(line[-1])):
                idxs=st.query(p); found=False
                for j in idxs:
                    if j==i: continue
                    if geoms[j].distance(p)<=50: found=True; break
                if not found: iso+=1
        if iso>=len(lines)*2 and f['properties']['length_m']<200 and f['properties']['class'] in ('Local','County Road'):
            continue
        keep.append(f)
    print('isolation removed',len(feats)-len(keep))
    # components via endpoint union-find
    edges,find,Pall=uf_components(keep,60)
    comp_len=defaultdict(float); comp_feats=defaultdict(int)
    for a,b,w,i in edges:
        root=find(a); comp_len[root]+=w/1000; comp_feats[root]+=1
    total=sum(comp_len.values()); best=max(comp_len.items(),key=lambda kv:kv[1]) if comp_len else (0,0)
    # arterial diameter via networkx
    import networkx as nx
    AG=nx.Graph()
    for f in keep:
        if f['properties']['class']=='Local': continue
        g=f['geometry']; lines=[g['coordinates']] if g['type']=='LineString' else g['coordinates']
        for line in lines:
            if len(line)<2: continue
            a=round(line[0][0]/60); b=round(line[-1][0]/60); ay=round(line[0][1]/60); by=round(line[-1][1]/60)
            AG.add_edge((a,ay),(b,by),weight=LineString(line).length)
    if AG.number_of_nodes():
        compsA=sorted(nx.connected_components(AG),key=len,reverse=True)
        GA=AG.subgraph(compsA[0]); diam=nx.diameter(GA,weight='weight')/1000 if nx.is_connected(GA) else 0
    else: diam=0
    def dens(cx,cy,r):
        pt=Point(E0+cx,N0+cy); circle=pt.buffer(r); L=0
        y0=N0+cy-r; y1=N0+cy+r
        for f in keep:
            if f['properties']['length_m']<20: continue
            g=f['geometry']; lines=[g['coordinates']] if g['type']=='LineString' else g['coordinates']
            for line in lines:
                if max(p[1] for p in line)<y0 or min(p[1] for p in line)>y1: continue
                ls=LineString(line)
                if ls.distance(pt)<=r: L+=ls.intersection(circle).length
        return L/1000/(math.pi*r*r/1e6)
    urban=[dens(*c,2200) for c in [(4500,14000),(23000,13000),(14000,5500)]]
    rural=[dens(*c,5200) for c in [(4500,14000),(23000,13000),(14000,5500)]]
    by=Counter(); length=Counter()
    for f in keep:
        by[f['properties']['class']]+=1; length[f['properties']['class']]+=f['properties']['length_m']
    fc2=dict(type='FeatureCollection',name='roads',crs=dict(type='name',properties=dict(name='urn:ogc:def:crs:EPSG::3310')),features=keep)
    with open(os.path.join(OUT,'roads.geojson'),'w',encoding='utf-8') as f: json.dump(fc2,f,ensure_ascii=False,separators=(',',':'))
    stats=dict(features=len(keep),by_class=dict(by),length_km={k:round(v/1000,1) for k,v in length.items()},total_length_km=round(total,1),
        components=len(comp_len),largest_component_km=round(best[1],1),largest_share=round(best[1]/max(total,1),3),
        arterial_diameter_km=round(diam,2),bridges=sum(1 for f in keep if f['properties'].get('bridge')),
        tunnels=sum(1 for f in keep if f['properties'].get('treatment')=='tunnel'),cut_fill=sum(1 for f in keep if f['properties'].get('treatment')=='cut_and_fill'),
        steep_streets=sum(1 for f in keep if f['properties'].get('treatment')=='steep_street'),
        urban_density_km_per_km2=[round(x,2) for x in urban],rural_density_km_per_km2=[round(x,2) for x in rural],
        urban_rural_ratio=round(float(np.mean(urban)/max(np.mean(rural),1e-6)),2))
    json.dump(stats,open(os.path.join(VAL,'stage2_stats.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
    print(json.dumps(stats,ensure_ascii=False,indent=2))
if __name__=='__main__': main()

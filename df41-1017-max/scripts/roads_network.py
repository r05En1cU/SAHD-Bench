
# -*- coding: utf-8 -*-
"""Stage 2b: intercity least-cost corridors, grade treatment, connectivity, final roads.geojson."""
import numpy as np, os, sys, json, math, heapq
from collections import Counter, defaultdict
from shapely.geometry import LineString, mapping, Point
from shapely.ops import unary_union
from scipy.spatial import cKDTree
import networkx as nx
sys.path.insert(0,r'D:\SAHD-Bench\df41\scripts')
from lib_terrain import PX,W,H,E0,N0,INTERIM
ROOT=r'D:\SAHD-Bench\df41'; OUT=os.path.join(ROOT,'02_roads'); VAL=os.path.join(ROOT,'validation'); os.makedirs(VAL,exist_ok=True)
z=np.load(os.path.join(INTERIM,'terrain_smooth.npy')).astype(float)
water=np.load(os.path.join(INTERIM,'water_smooth.npy')).astype(bool)
# slope
gy,gx=np.gradient(z,PX,PX); slope=np.hypot(gx,gy)
LAND=~water
OFFS=[(-1,-1,1.41421356),(-1,0,1.0),(-1,1,1.41421356),(0,-1,1.0),(0,1,1.0),(1,-1,1.41421356),(1,0,1.0),(1,1,1.41421356)]

def cell_xy(r,c): return (E0+(c+0.5)*PX, N0+(r+0.5)*PX)
def xy_cell(x,y):
    c=int((x-E0)//PX); r=int((y-N0)//PX); return max(0,min(H-1,r)),max(0,min(W-1,c))

def nearest_land(x,y):
    r,c=xy_cell(x,y)
    if LAND[r,c]: return r,c
    best=None; bd=1e18
    for rr in range(max(0,r-40),min(H,r+41)):
        for cc in range(max(0,c-40),min(W,c+41)):
            if LAND[rr,cc]:
                d=(rr-r)**2+(cc-c)**2
                if d<bd: bd=d; best=(rr,cc)
    return best if best else (r,c)

def astar(start,goal,maxiter=300000):
    sr,sc=start; gr,gc=goal
    if not LAND[sr,sc] or not LAND[gr,gc]: return None
    start_i=sr*W+sc; goal_i=gr*W+gc
    h0=math.hypot(sr-gr,sc-gc)*PX
    openh=[(h0,0.0,start_i)]; g={start_i:0.0}; came={}
    while openh:
        f,gc,cur=heapq.heappop(openh)
        if gc!=g.get(cur): continue
        if cur==goal_i:
            path=[]; u=cur
            while u in came: path.append(divmod(u,W)); u=came[u]
            path.append((sr,sc)); return path[::-1]
        r,c=divmod(cur,W); gz=float(z[r,c]); gs=float(slope[r,c])
        for dr,dc,dist in OFFS:
            rr,cc=r+dr,c+dc
            if not(0<=rr<H and 0<=cc<W) or water[rr,cc]: continue
            nb=rr*W+cc
            dz=abs(float(z[rr,cc])-gz)
            grade=dz/(dist*PX)
            step=dist*PX*(1.0+45.0*min(grade,1.5)**2+4.0*min(gs,1.5)**2)
            ng=g[cur]+step
            if ng<g.get(nb,1e18):
                g[nb]=ng; came[nb]=cur
                hr=math.hypot((rr-gr),(cc-gc))*PX
                heapq.heappush(openh,(ng+hr,ng,nb))
        if len(g)>maxiter: break
    return None

def smooth_path(pts):
    coords=[cell_xy(r,c) for r,c in pts]
    for _ in range(2):
        nn=[coords[0]]
        for i in range(len(coords)-1):
            p,q=coords[i],coords[i+1]
            nn.append((.75*p[0]+.25*q[0],.75*p[1]+.25*q[1])); nn.append((.25*p[0]+.75*q[0],.25*p[1]+.75*q[1]))
        nn.append(coords[-1]); coords=nn
    return LineString(coords).simplify(12,preserve_topology=True)

def sample_z(x,y):
    r,c=xy_cell(x,y); return float(z[r,c]),bool(water[r,c])

def grade_treatment(ls,klass):
    coords=list(ls.coords); maxg=0.0; bridge=False
    for i in range(len(coords)-1):
        x0,y0=coords[i]; x1,y1=coords[i+1]
        d=math.hypot(x1-x0,y1-y0)
        if d<1: continue
        z0,w0=sample_z(x0,y0); z1,w1=sample_z(x1,y1)
        if w0 or w1: bridge=True
        gr=abs(z1-z0)/d; maxg=max(maxg,gr)
    if bridge: treat='bridge'
    elif klass in ('Interstate','US Highway','State Route'):
        if maxg>0.12: treat='tunnel'
        elif maxg>0.08: treat='cut_and_fill'
        else: treat='at_grade'
    elif klass=='Local':
        treat='steep_street' if maxg>0.08 else 'at_grade'
    else:
        treat='cut_and_fill' if maxg>0.08 else 'at_grade'
    return round(maxg*100,2),treat,bridge

def load_roads():
    fc=json.load(open(os.path.join(OUT,'roads_city.geojson'),encoding='utf-8'))
    return fc['features']

def endpoints(feats):
    coords=[]; owner=[]
    for i,f in enumerate(feats):
        g=f['geometry']; cs=g['coordinates']
        if g['type']=='LineString':
            coords.append(cs[0]); coords.append(cs[-1]); owner+= [i,i]
        elif g['type']=='MultiLineString':
            for line in cs:
                coords.append(line[0]); coords.append(line[-1]); owner+=[i,i]
    return np.array(coords),owner

def make_euclidean_graph(feats, tol=35):
    graph=nx.Graph(); node_keys={}
    def key(p): return (round(p[0]/tol),round(p[1]/tol))
    for i,f in enumerate(feats):
        g=f['geometry']; lines=[g['coordinates']] if g['type']=='LineString' else g['coordinates']
        for line in lines:
            if len(line)<2: continue
            a=key(line[0]); b=key(line[-1])
            graph.add_node(a,xy=line[0]); graph.add_node(b,xy=line[-1])
            graph.add_edge(a,b,weight=LineString(line).length,feature=i)
    return graph

def connect_components(feats):
    graph=make_euclidean_graph(feats)
    comps=list(nx.connected_components(graph))
    comps=sorted(comps,key=lambda c:-sum(graph.nodes[n].get('weight',0) for n in c))
    # pick largest by node count
    comps=sorted(comps,key=len,reverse=True)
    print('components before',len(comps),'largest nodes',len(comps[0]))
    added=[]
    if len(comps)<=1: return added
    # connect every other component to largest via least-cost path between nearest nodes
    main=comps[0]
    for ci,cmp in enumerate(comps[1:],1):
        best=None; bd=1e18
        # nearest pair; cap sample
        for n in list(cmp)[:500]:
            x,y=graph.nodes[n]['xy']
            for m in main:
                x2,y2=graph.nodes[m]['xy']
                d=(x-x2)**2+(y-y2)**2
                if d<bd: bd=d; best=((x,y),(x2,y2))
        if best is None: continue
        a=nearest_land(*best[0]); b=nearest_land(*best[1])
        path=astar(a,b,maxiter=200000)
        if path is None: continue
        ls=smooth_path(path); maxg,tr,bridge=grade_treatment(ls,'County Road')
        feat=dict(type='Feature',properties=dict(layer='road',region='connector',county='intercity',**{'class':'County Road'},class_rank=4,
            route='',name_1992='Intercomponent connector',cfcc='',density_1990=0,lanes=2,length_m=round(ls.length,1),
            source='DEM least-cost connector',max_grade_pct=maxg,treatment=tr,bridge=bridge),geometry=mapping(ls))
        feats.append(feat); added.append(feat)
        # update main graph with this connector endpoints loosely
        main.add((round(best[0][0]/35),round(best[0][1]/35))); main.add((round(best[1][0]/35),round(best[1][1]/35)))
    return added

def main():
    feats=load_roads()
    print('city features',len(feats))
    # road node kdtree for portal selection
    pts=[]; owners=[]
    for i,f in enumerate(feats):
        g=f['geometry']; lines=[g['coordinates']] if g['type']=='LineString' else g['coordinates']
        for line in lines:
            pts.append(line[0]); pts.append(line[-1]); owners+=[i,i]
    P=np.array(pts); tree=cKDTree(P)
    corridors=[
      dict(name='San Andreas Freeway',route='I-5',klass='Interstate',lanes=4,target_a=(10500,10500),target_b=(14000,8800)),
      dict(name='Las Venturas Highway',route='I-15',klass='Interstate',lanes=4,target_a=(16800,6500),target_b=(20200,11200)),
      dict(name='Harry Gold Parkway',route='US-95',klass='US Highway',lanes=2,target_a=(16000,15000),target_b=(19800,14500)),
    ]
    for c in corridors:
        i0=int(tree.query(c['target_a'])[1]); i1=int(tree.query(c['target_b'])[1])
        pt0=tuple(P[i0]); pt1=tuple(P[i1])
        a=nearest_land(*pt0); b=nearest_land(*pt1)
        print('corridor',c['name'],'portal',pt0,pt1,'astar start',a,b)
        path=astar(a,b,maxiter=500000)
        if path is None:
            print('A* failed',c['name']); continue
        ls=smooth_path(path)
        # add connectors from actual road nodes to path endpoints
        node0=pt0; node1=pt1
        start_xy=cell_xy(*path[0]); end_xy=cell_xy(*path[-1])
        # build one line: portal->path start + path + end->portal
        pts_full=[node0]
        if math.hypot(node0[0]-start_xy[0],node0[1]-start_xy[1])>20: pts_full.append(start_xy)
        pts_full+=list(ls.coords)
        if math.hypot(node1[0]-end_xy[0],node1[1]-end_xy[1])>20: pts_full.append(end_xy)
        pts_full.append(node1)
        full=LineString(pts_full).simplify(10,preserve_topology=True)
        maxg,treat,bridge=grade_treatment(full,c['klass'])
        feat=dict(type='Feature',properties=dict(layer='road',region='intercity',county='intercity',**{'class':c['klass']},
            class_rank={'Interstate':1,'US Highway':2}[c['klass']],route=c['route'],name_1992=c['name'],cfcc='',density_1990=0,
            lanes=c['lanes'],length_m=round(full.length,1),source='DEM least-cost 1992 alignment',
            max_grade_pct=maxg,treatment=treat,bridge=bridge,connectivity_role='intercity'),geometry=mapping(full))
        feats.append(feat)
        print(' added',c['name'],'length km',round(full.length/1000,2),'grade',maxg,treat)
    # grade/treatment/bridge for city features
    for f in feats:
        if 'max_grade_pct' not in f['properties']:
            g=f['geometry']; ls=LineString(g['coordinates']) if g['type']=='LineString' else unary_union([LineString(l) for l in g['coordinates']])
            maxg,tr,br=grade_treatment(ls,f['properties']['class'])
            f['properties']['max_grade_pct']=maxg; f['properties']['treatment']=tr; f['properties']['bridge']=br
    added=connect_components(feats)
    # remove tiny components after connectors: component analysis on endpoint graph
    graph=make_euclidean_graph(feats)
    comps=list(nx.connected_components(graph))
    # map feature to component; drop features in comps with <2 features if not intercity
    comp_feats=defaultdict(set)
    for n in graph.nodes:
        for e in graph.edges(n,data=True):
            comp_feats[id(comps)]=comp_feats.get(id(comps),set())
    # simpler: count features per component via edges
    node_comp={n:i for i,cc in enumerate(comps) for n in cc}
    fcomp=defaultdict(set)
    for i,f in enumerate(feats):
        g=f['geometry']; line=g['coordinates'] if g['type']=='LineString' else g['coordinates'][0]
        if len(line)>=2:
            a=(round(line[0][0]/35),round(line[0][1]/35)); b=(round(line[-1][0]/35),round(line[-1][1]/35))
            ci=node_comp.get(a,node_comp.get(b,-1)); fcomp[ci].add(i)
    main_ci=max(fcomp,key=lambda k:len(fcomp[k])) if fcomp else -1
    keep=[f for i,f in enumerate(feats) if i in fcomp.get(main_ci,set()) or f['properties'].get('connectivity_role')=='intercity']
    # ensure no duplicate features
    print('kept after component prune',len(keep),'from',len(feats),'components',len(fcomps:=fcomp))
    # stats
    by=Counter(); length=Counter()
    for f in keep:
        by[f['properties']['class']]+=1; length[f['properties']['class']]+=f['properties']['length_m']
    fc=dict(type='FeatureCollection',name='roads',crs=dict(type='name',properties=dict(name='urn:ogc:def:crs:EPSG::3310')),features=keep)
    with open(os.path.join(OUT,'roads.geojson'),'w',encoding='utf-8') as f: json.dump(fc,f,ensure_ascii=False,separators=(',',':'))
    stats=dict(features=len(keep),by_class=dict(by),length_km={k:round(v/1000,1) for k,v in length.items()},
        bridges=sum(1 for f in keep if f['properties'].get('bridge')), tunnels=sum(1 for f in keep if f['properties'].get('treatment')=='tunnel'),
        cut_fill=sum(1 for f in keep if f['properties'].get('treatment')=='cut_and_fill'))
    json.dump(stats,open(os.path.join(VAL,'stage2_stats.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
    print(json.dumps(stats,ensure_ascii=False,indent=2))
    # save features for stage3
    with open(os.path.join(OUT,'roads_stage2.geojson'),'w',encoding='utf-8') as f: json.dump(fc,f,ensure_ascii=False,separators=(',',':'))
if __name__=='__main__': main()

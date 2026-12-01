
# -*- coding: utf-8 -*-
"""Roads final: corridors, grades, isolation filter, connectivity stats."""
import numpy as np, os, sys, json, math
from collections import Counter, defaultdict
from shapely.geometry import LineString, Point, mapping
from shapely.ops import unary_union
from shapely.strtree import STRtree
from scipy.spatial import cKDTree
import networkx as nx
sys.path.insert(0,r'D:\SAHD-Bench\df41\scripts')
from lib_terrain import PX,W,H,E0,N0,INTERIM
import roads_network as RN
ROOT=r'D:\SAHD-Bench\df41'; OUT=os.path.join(ROOT,'02_roads'); VAL=os.path.join(ROOT,'validation')

def main():
    fc=json.load(open(os.path.join(OUT,'roads_city.geojson'),encoding='utf-8'))
    feats=fc['features']; print('city',len(feats))
    pts=[]; owners=[]
    for i,f in enumerate(feats):
        g=f['geometry']; lines=[g['coordinates']] if g['type']=='LineString' else g['coordinates']
        for line in lines:
            pts.append(line[0]); pts.append(line[-1]); owners+=[i,i]
    P=np.array(pts); tree=cKDTree(P)
    corridors=[
      dict(name='San Andreas Freeway',route='I-5',klass='Interstate',lanes=4,target_a=(E0+9500,N0+10000),target_b=(E0+14000,N0+9000)),
      dict(name='Las Venturas Highway',route='I-15',klass='Interstate',lanes=4,target_a=(E0+17000,N0+6500),target_b=(E0+20000,N0+11000)),
      dict(name='Harry Gold Parkway',route='US-95',klass='US Highway',lanes=2,target_a=(E0+16500,N0+15500),target_b=(E0+19500,N0+15000)),
    ]
    for c in corridors:
        i0=int(tree.query(c['target_a'])[1]); i1=int(tree.query(c['target_b'])[1])
        pt0=tuple(float(v) for v in P[i0]); pt1=tuple(float(v) for v in P[i1])
        a=RN.nearest_land(*pt0); b=RN.nearest_land(*pt1)
        path=RN.astar(a,b,maxiter=600000)
        if path is None:
            print('A* failed',c['name']); continue
        ls=RN.smooth_path(path)
        start_xy=RN.cell_xy(*path[0]); end_xy=RN.cell_xy(*path[-1])
        fullpts=[pt0]
        if math.hypot(pt0[0]-start_xy[0],pt0[1]-start_xy[1])>15: fullpts.append(start_xy)
        fullpts+=list(ls.coords)
        if math.hypot(pt1[0]-end_xy[0],pt1[1]-end_xy[1])>15: fullpts.append(end_xy)
        fullpts.append(pt1)
        full=LineString(fullpts).simplify(8,preserve_topology=True)
        maxg,tr,br=RN.grade_treatment(full,c['klass'])
        feats.append(dict(type='Feature',properties=dict(layer='road',region='intercity',county='intercity',**{'class':c['klass']},
            class_rank={'Interstate':1,'US Highway':2}[c['klass']],route=c['route'],name_1992=c['name'],cfcc='',density_1990=0,
            lanes=c['lanes'],length_m=round(full.length,1),source='DEM least-cost 1992 alignment',max_grade_pct=maxg,
            treatment=tr,bridge=br,connectivity_role='intercity'),geometry=mapping(full)))
        print(c['name'],'len km',round(full.length/1000,1),'grade',maxg,tr)
    # grade existing
    for f in feats:
        if 'max_grade_pct' not in f['properties']:
            g=f['geometry']; ls=LineString(g['coordinates']) if g['type']=='LineString' else unary_union([LineString(l) for l in g['coordinates']])
            maxg,tr,br=RN.grade_treatment(ls,f['properties']['class'])
            f['properties']['max_grade_pct']=maxg; f['properties']['treatment']=tr; f['properties']['bridge']=br
    # remove isolated one-segment stubs: both endpoints >60m from any other line
    geoms=[]; fidx=[]
    for i,f in enumerate(feats):
        g=f['geometry']; lines=[g['coordinates']] if g['type']=='LineString' else g['coordinates']
        for line in lines:
            if len(line)>=2: geoms.append(LineString(line)); fidx.append(i)
    st=STRtree(geoms)
    keep=[]
    for i,f in enumerate(feats):
        g=f['geometry']; line=g['coordinates'] if g['type']=='LineString' else g['coordinates'][0]
        a=Point(line[0]); b=Point(line[-1]); iso=0
        for p in (a,b):
            idxs=st.query(p, predicate='dwithin', distance=70) if False else st.query(p)
            found=False
            for j in idxs:
                if j==i: continue
                if geoms[j].distance(p)<=70: found=True; break
            if not found: iso+=1
        if iso==2 and f['properties']['length_m']<250 and f['properties']['class'] in ('Local','County Road'):
            continue
        keep.append(f)
    print('after isolation filter',len(keep),'removed',len(feats)-len(keep))
    # connectivity stats on 60m endpoint grid
    G=nx.Graph(); totals=defaultdict(float)
    def key(p): return (round(p[0]/60),round(p[1]/60))
    for f in keep:
        g=f['geometry']; lines=[g['coordinates']] if g['type']=='LineString' else g['coordinates']
        for line in lines:
            if len(line)<2: continue
            a=key(line[0]); b=key(line[-1]); w=LineString(line).length
            G.add_node(a); G.add_node(b); G.add_edge(a,b,weight=w)
    comps=list(nx.connected_components(G))
    comps=sorted(comps,key=len,reverse=True)
    largest=comps[0]; lw=sum(G[u][v]['weight'] for u,v in G.subgraph(largest).edges())/1000
    totalw=sum(G[u][v]['weight'] for u,v in G.edges())/1000
    # arterial subgraph diameter
    AG=nx.Graph()
    for f in keep:
        if f['properties']['class']=='Local': continue
        g=f['geometry']; lines=[g['coordinates']] if g['type']=='LineString' else g['coordinates']
        for line in lines:
            if len(line)<2: continue
            a=key(line[0]); b=key(line[-1]); w=LineString(line).length
            AG.add_edge(a,b,weight=w)
    if AG.number_of_nodes():
        compsA=sorted(nx.connected_components(AG),key=len,reverse=True)
        GA=AG.subgraph(compsA[0]); diam=nx.diameter(GA,weight='weight')/1000 if nx.is_connected(GA) else 0
    else: diam=0
    by=Counter(); length=Counter()
    for f in keep:
        by[f['properties']['class']]+=1; length[f['properties']['class']]+=f['properties']['length_m']
    fc2=dict(type='FeatureCollection',name='roads',crs=dict(type='name',properties=dict(name='urn:ogc:def:crs:EPSG::3310')),features=keep)
    with open(os.path.join(OUT,'roads.geojson'),'w',encoding='utf-8') as f: json.dump(fc2,f,ensure_ascii=False,separators=(',',':'))
    # urban/rural density (provisional circles)
    def density_in(cx,cy,r):
        area=math.pi*r*r/1e6
        L=0.0
        for f in keep:
            g=f['geometry']; lines=[g['coordinates']] if g['type']=='LineString' else g['coordinates']
            for line in lines:
                ls=LineString(line)
                if ls.distance(Point(cx,cy))<r:
                    L+=ls.intersection(Point(cx,cy).buffer(r)).length
        return L/1000/area
    urban=[]; rural=[]
    for cx,cy in [(4500,14000),(23000,13000),(14000,5500)]:
        urban.append(density_in(cx,cy,2200))
        rural.append(density_in(cx,cy,5200))
    stats=dict(features=len(keep),by_class=dict(by),length_km={k:round(v/1000,1) for k,v in length.items()},
        total_length_km=round(totalw,1),components=len(comps),largest_component_km=round(lw,1),largest_share=round(lw/max(totalw,1),3),
        arterial_diameter_km=round(diam,2),bridges=sum(1 for f in keep if f['properties'].get('bridge')),
        tunnels=sum(1 for f in keep if f['properties'].get('treatment')=='tunnel'),
        cut_fill=sum(1 for f in keep if f['properties'].get('treatment')=='cut_and_fill'),
        urban_density_km_per_km2=[round(x,2) for x in urban],rural_density_km_per_km2=[round(x,2) for x in rural],
        urban_rural_ratio=round(float(np.mean(urban)/max(np.mean(rural),1e-6)),2))
    json.dump(stats,open(os.path.join(VAL,'stage2_stats.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
    print(json.dumps(stats,ensure_ascii=False,indent=2))
if __name__=='__main__': main()

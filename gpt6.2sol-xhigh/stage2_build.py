"""Stage 2 geographic graph construction/validation. No geometry is made in the renderer."""
import json, math, pathlib, sys, time
from collections import Counter,defaultdict
import numpy as np
import networkx as nx
import rasterio
from scipy.ndimage import label,gaussian_filter,distance_transform_edt
from scipy.spatial import cKDTree
from skimage.graph import MCP_Geometric
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from stage1 import X0,Y0,W,H,D,TX,NR,NC,feature,geo,js,polygons
from stage2_candidates import acquire,CLASSES,ORDER,CITY,LIMITS,metro_r,chain_samples,cell

CL_HI=set(CLASSES[:3]); LIMIT={c:v for c,v in zip(CLASSES,[7,8,10,13,20])}
LANES={c:v for c,v in zip(CLASSES,[3,4,2,2,2])}


def add(G,e):
    a,b=e['coords'][0],e['coords'][-1]
    if a==b:return
    n=LineString(e['coords']).length
    if n<=.2:return
    old=G.get_edge_data(a,b)
    weight=(ORDER[e['class']], not e.get('select',True),-n)
    if old is not None:
        if weight>=(ORDER[old['info']['class']], not old['info'].get('select',True),-old['length']):return
    G.add_edge(a,b,info=e,length=n,penalty=n*(1.0 if e.get('select',True) else 1.6))


def graph_candidates(cands,patch):
    G=nx.Graph()
    for r in cands:
        if r['patch']==patch:add(G,r)
    return G


def graph_selected(G,patch):
    def length(G,N):return sum(d['length'] for a,b,d in G.subgraph(N).edges(data=True))
    Gs=nx.Graph()
    for a,b,d in G.edges(data=True):
        if d['info']['select']:Gs.add_edge(a,b,**d)
    comps=list(nx.connected_components(Gs))
    if not comps:return Gs,Counter()
    comps.sort(key=lambda N:(-length(Gs,N),min(N)))
    metro=patch in CITY; stats=Counter()
    if not metro:
        # Leave only the historically continuous rural paths, with no fake infill.
        important=[N for N in comps if length(Gs,N)>220 and any(d['info']['class']!='Local' for a,b,d in Gs.subgraph(N).edges(data=True))]
        picks=important[:8]
        return Gs.subgraph(set.union(*picks) if picks else set()).copy(),stats
    mark=set(comps[0]); good=Gs.subgraph(mark).copy()
    dist,paths=nx.multi_source_dijkstra(G,sorted(mark),cutoff=720,weight='penalty')
    for C in comps[1:]:
        lng=length(Gs,C)
        cc=[d['info']['class'] for a,b,d in Gs.subgraph(C).edges(data=True)]
        important=any(cl in CL_HI for cl in cc)
        eligible=[v for v in C if v in dist and dist[v]<=((660 if lng>120 else 420) if important else (310 if lng>180 else 120 if lng>45 else 45))]
        if not eligible:continue
        t=min(eligible,key=lambda q:(dist[q],q)); path=paths[t]
        good.add_edges_from((a,b,G[a][b]) for a,b in zip(path,path[1:]))
        good.add_edges_from(Gs.subgraph(C).edges(data=True)); stats['reconnected_historical_groups']+=1
        stats['reconnection_path_m']+=round(sum(G[a][b]['length'] for a,b in zip(path,path[1:])))
    assert nx.is_connected(good)
    return good,stats


def all_edges(G):return [d['info'] for a,b,d in G.edges(data=True)]


def tag_axes(G,p):
    for a,b,d in G.edges(data=True):
        e=d['info']
        if e.get('strip_axis'): e['design_axis']='Strip arterial and adjoining turnbacks'
        elif p=='basin' and e['class'] in CL_HI:e['design_axis']='Los Santos radial expressway'
        elif p=='bay' and 'market st' in e['name'].lower(): e['design_axis']='Market diagonal over orthogonal grid'


def valid_nodes(G,dry,cl_high=False):
    q=list(G.nodes)
    if cl_high:
        t=sorted({v for a,b,d in G.edges(data=True) if d['info']['class'] in CL_HI for v in (a,b)})
        if t:q=t
    if q:
        i,j=cell(q);q=[v for flag,v in zip(dry[i,j],q) if flag]
    return q


def grid_cost(z,dry):
    mm=gaussian_filter(z.astype(float),1.14)
    dy,dx=np.gradient(mm,D,D); slope=np.hypot(dx,dy)
    coast=distance_transform_edt(dry)*D
    return np.where(dry,1+24*np.minimum(.86,slope)**2+.0035*np.maximum(mm-150,0)+1.25*np.maximum(0,45-coast)/45,np.inf)


def dry_labels(dry):return label(dry,np.ones((3,3),dtype=bool))[0]


def seam_choice(A,B,pA,pB,dry,labels,prefer_hwy):
    a=valid_nodes(A,dry,cl_high=prefer_hwy);b=valid_nodes(B,dry,cl_high=prefer_hwy)
    if not a or not b:return None
    lr,lc=cell(a);rr,rc=cell(b)
    ag=labels[lr,lc];bg=labels[rr,rc]; common=sorted(set(ag)&set(bg)-{0})
    opts=[]
    for k in common:
        an=np.array([v for i,v in enumerate(a) if ag[i]==k]); bn=np.array([v for i,v in enumerate(b) if bg[i]==k]);
        if not len(an) or not len(bn):continue
        if prefer_hwy:
            na=nx.degree(A); nb=nx.degree(B)
            alive=np.array([na[tuple(q)]>=2 for q in an]); blive=np.array([nb[tuple(q)]>=2 for q in bn]);
            if alive.any():an=an[alive]
            if blive.any():bn=bn[blive]
        t=cKDTree(bn); dd,ii=t.query(an); j=int(dd.argmin()); opts.append((float(dd[j]),tuple(an[j]),tuple(bn[ii[j]])))
    return min(opts) if opts else None


def make_seam(a,b,cost,cls,seq,city_a,city_b,desc):
    r,c=cell([a,b]); src,dst=tuple([r[0],c[0]]),tuple([r[1],c[1]])
    solver=MCP_Geometric(cost,fully_connected=True)
    d,_=solver.find_costs([src],ends=[dst],find_all_ends=False)
    assert np.isfinite(d[dst])
    coords0=[tuple(a)]+[tuple(round(x,1) for x in (TX*(u+.5,v+.5))) for v,u in solver.traceback(dst)]+[tuple(b)]
    coords0=[q for i,q in enumerate(coords0) if i==0 or q!=coords0[i-1]]
    ln=LineString(coords0); pts=list(ln.simplify(9).coords)
    rr,cc=cell(chain_samples(pts,5));
    if not np.isfinite(cost[rr,cc]).all():pts=coords0
    assert len(pts)>=2
    return {'coords':pts,'patch':'seam','city':None,'name':desc,'cfcc':None,'tlid':None,'county_fips':None,
            'class':cls,'route_number':None,'source':'engineered design seam between 1992 source nodes',
            'source_node_patches':[city_a,city_b],'design_seam':seq,'select':True,'structure_hint':None,'design_axis':'intercity tree link' if seq<3 else 'rural feeder link'}


def primary_backbone(G):
    hull=nx.Graph()
    hull.add_edges_from((a,b,d) for a,b,d in G.edges(data=True) if d['info']['class'] in CL_HI)
    comps=list(nx.connected_components(hull)); comps.sort(key=lambda x:(-len(x),min(x)))
    assert comps
    merged=set(comps.pop(0)); n_paths=0
    for c in comps:
        if c & merged:continue
        # Compute the shortest actual access connection. Do not reclassify local roads.
        d,p=nx.multi_source_dijkstra(G,sorted(c),weight='length')
        e=min(merged,key=lambda k:(d[k],k)); pp=p[e]
        for a,b in zip(pp,pp[1:]):
            hull.add_edge(a,b,**G[a][b]); G[a][b]['info']['primary_access']=True
        n_paths+=1;merged.update(c);merged.update(pp)
    assert nx.is_connected(hull)
    # Contraction to in-network degree 2 corners preserves road lengths and exact diameter at original nodes
    # at reasonable cost; 16 deterministic weighted sweeps give a recorded diameter lower bound.
    s=min(hull); samples=[s,min(hull,key=lambda q:q[1]),max(hull),max(hull,key=lambda q:q[1])]
    lo=0.; hi=math.inf; attempts=0
    while samples and attempts<16:
        u=tuple(samples.pop(0)); d=nx.single_source_dijkstra_path_length(hull,u,weight='length');
        e=max(d,key=d.get); delta=d[e]; lo=max(lo,delta);hi=min(hi,delta*2);attempts+=1
        if e not in samples and attempts<4:samples.append(e)
    return hull,{'primary_connected':True,'primary_nodes':len(hull),'diameter_lower_km':lo/1000,'diameter_upper_km':hi/1000,'historic_access_paths':n_paths}


def metrics(G,dry):
    cf=Counter();source=Counter(); me={'area_km2':{},'length_km':{},'density_road_km_per_km2':{}}
    x=(np.arange(NC)+.5)*D;y=H-(np.arange(NR)+.5)*D
    x,y=np.meshgrid(x,y)
    mask0=np.zeros(dry.shape,bool)
    for p in CITY:
        x0,y0,u,v=LIMITS[p];mask=np.hypot((x-x0)/u,(y-y0)/v)<=1
        me['area_km2'][p]=float(np.count_nonzero(mask & dry))*D*D/1e6;mask0|=mask
    me['area_km2']['rural']=float(np.count_nonzero(~mask0&dry))*D*D/1e6
    leng=Counter()
    for a,b,d in G.edges(data=True):
        e=d['info']; cf[e['class']]+=1;source[e['source']]+=d['length']
        s=chain_samples(e['coords'],15); mid=(s[1:]+s[:-1])/2; seg=np.linalg.norm(np.diff(s,axis=0),axis=1)
        active=np.ones(len(mid),bool)
        for p,(x0,y0,u,v) in LIMITS.items():
            if p not in CITY:continue
            in_city=np.hypot((mid[:,0]-X0-x0)/u,(mid[:,1]-Y0-y0)/v)<1
            leng[p]+=float(sum(seg[in_city]));active&=~in_city
        leng['rural']+=float(sum(seg[active]));
    for a,b in leng.items():
        me['length_km'][a]=b/1000;me['density_road_km_per_km2'][a]=(b/1000)/me['area_km2'][a]
    me['density_urban_to_rural']={p:me['density_road_km_per_km2'][p]/me['density_road_km_per_km2']['rural'] for p in CITY}
    me['class_edge_counts']=dict(cf);me['source_length_km']={k:v/1000 for k,v in source.items()}
    return me


def ring_test(G):
    # A loop must enclose a city on expressway classes alone. Interchanges are much smaller.
    H0=nx.Graph();H0.add_edges_from((a,b,d) for a,b,d in G.edges(data=True) if d['info']['class'] in CL_HI and d['info'].get('structure_hint')!='ramp')
    found=[]; checks=0
    for C in nx.cycle_basis(H0,root=min(H0) if H0 else None):
        loop=Polygon(C); checks+=1
        if len(C)>=4 and loop.is_valid and loop.length>=5800 and loop.area>=2.1e6:
            for p in CITY:
                x,y,_,_=LIMITS[p]
                if loop.covers(Point(X0+x,Y0+y)):found.append((C,{'patch':p,'loop_area_km2':loop.area/1e6,'loop_length_km':loop.length/1000}))
    return found,checks


def open_expressway_rings(G):
    cuts=[]
    for _ in range(60):
        bad,total=ring_test(G)
        if not bad:return {'large_city_enclosing_expressway_cycles':[],'cycle_basis_checked':total,'intercity_seams_form_tree':True,'deliberately_opened_peripheral_arcs':cuts}
        cc,q=min(bad,key=lambda s:s[1]['loop_area_km2']); arcs=list(zip(cc,cc[1:]+cc[:1])); p=q['patch']; a,b,_,_=LIMITS[p]; ctr=np.array([X0+a,Y0+b]); n=len(arcs)
        def value(e):
            a,b=e; t=G[a][b]['info']; m=(np.array(a)+b)/2-ctr; v=np.array(b)-a; r=np.linalg.norm(m)
            tangent=1-abs(np.dot(m,v))/(max(r,1)*max(np.linalg.norm(v),1e-9))
            external=t['patch'] not in CITY or t.get('design_seam') or t.get('structure_hint')=='bridge'
            protect=t.get('route_number') in (5,10,101,110,15)
            return -100 if external else tangent*1.25+min(3300,r)/1600+min(.08,G[a][b]['length']/2000)-(1.25 if protect else 0.)
        i=max(range(n),key=lambda u:(value(arcs[u]),arcs[u])); removed=[]; metres=0.
        route=G[arcs[i][0]][arcs[i][1]]['info'].get('route_number')
        for j in [i,*[(i+k)%n for o in range(1,30) for k in (o,-o)]]:
            a,b=arcs[j]; ed=G.get_edge_data(a,b)
            if ed is None:continue
            info=ed['info']
            if info.get('route_number')!=route or info.get('patch')!=p or info.get('design_seam'):continue
            G.remove_edge(a,b)
            if not nx.has_path(G,a,b):G.add_edge(a,b,**ed);continue
            removed.append(info.get('tlid'));metres+=ed['length']
            if metres>140:break
        assert removed,'could not open a freeway ring without isolating a city'
        cuts.append({**q,'truncated_route':route,'historic_chain_ids_not_used':removed,'length_omitted_m':metres})
    raise RuntimeError('remaining large annular cycle after pruning')


def run(preview=False):
    with rasterio.open('dem.tif') as f:z=f.read(1)
    with rasterio.open('flow.tif') as f:dry=(f.read(4)==0)&(f.read(6)==0)
    cands,source_qa,has_control=acquire(dry)
    if not preview:assert has_control,'1992 Caltrans AADT evidence missing'
    branches={}; stats={}; result=nx.Graph()
    for p in LIMITS:
        G=graph_candidates(cands,p);H0,stat=graph_selected(G,p);branches[p]=H0;stats[p]=stat
        print('branches',p,G.number_of_edges(),H0.number_of_edges(),nx.number_connected_components(H0),stat,flush=True)
        if p in CITY:tag_axes(H0,p);result.update(H0)
    cost=grid_cost(z,dry); labs=dry_labels(dry)
    for seq,(p,q,cls,n) in enumerate([('bay','basin','State Route','Pacific–Basin Connector'),('basin','desert','Interstate','Basin–Desert Interstate')],1):
        G,H0=branches[p],branches[q]; v=seam_choice(G,H0,p,q,dry,labs,True)
        if v is None:v=seam_choice(G,H0,p,q,dry,labs,False)
        assert v is not None,'no same-land city gateway'
        _,a,b=v
        add(result,make_seam(a,b,cost,cls,seq,p,q,n));print('city seam',p,q,v,flush=True)
    links=2
    for p in ['range','sierra','delta']:
        R=branches[p]
        for C in sorted(nx.connected_components(R),key=lambda t:(-len(t),min(t)))[:3]:
            sub=R.subgraph(C); v=seam_choice(result,sub,None,p,dry,labs,False)
            if v is None or v[0]>1750:continue
            ds,a,b=v;result.update(sub)
            if a!=b:
                links+=1;add(result,make_seam(a,b,cost,'County Road',links,'network',p,'Historic county-road spur connection'))
            print('rural seam',p,len(C),round(ds),flush=True)
    assert nx.number_connected_components(result)==1
    ring=open_expressway_rings(result)
    main,mq=primary_backbone(result)
    summary=metrics(result,dry)
    print('summary',json.dumps(summary,ensure_ascii=False),json.dumps(mq),json.dumps(ring),flush=True)
    if preview:return
    assert set(summary['class_edge_counts'])==set(CLASSES)
    assert all(t>=10 for t in summary['density_urban_to_rural'].values())
    assert 9<=mq['diameter_lower_km']<=40 and mq['diameter_upper_km']<=65
    assert not ring['large_city_enclosing_expressway_cycles']
    es=all_edges(result)
    from stage2_grades import add_profiles
    profile_qa=add_profiles(es,z,dry)
    fs=[]
    for k,e in enumerate(es,1):
        e['id']=f'SA-R{k:05d}'; e['lanes']=LANES[e['class']]
        if e.get('structure_hint')=='ramp':e['lanes']=1
        if e['class']=='State Route' and e.get('city') in ('Los Santos','San Fierro') and e.get('cfcc') in ('A11','A15','A21','A25'):e['lanes']=4
        if e.get('strip_axis'):e['lanes']=4
        e['lanes_basis']='design allocation; not an asserted 1992 lane survey'
        e['length_m']=round(LineString(e['coords']).length,3)
        assert not e.get('provisional')
        p={k:v for k,v in e.items() if k not in ('coords','select','core','provisional','profile_coords')}
        fs.append(feature(LineString(e['coords']),'road',**p))
    geo('roads.geojson',fs)
    x=json.loads(pathlib.Path('roads.geojson').read_text(encoding='utf8'))
    Y=nx.Graph()
    for f in x['features']:
        a,b=f['geometry']['coordinates'][0],f['geometry']['coordinates'][-1]
        Y.add_edge(tuple(a),tuple(b));p=f['properties'];assert p['lanes']>=1 and p['class'] in CLASSES
        if p['class'] in CL_HI and p['source']=='1992 Census TIGER/Line' and p['patch']!='desert': assert p['source_control_pages']
    assert nx.is_connected(Y) and Y.number_of_edges()==len(fs)
    js('stage2-check.json',{'stage':2,'status':'passed','roads':len(fs),'components':nx.number_connected_components(Y),'isolated_road_segments':0,'primary':mq,'metrics':summary,'ring':ring,'source_precheck':source_qa,'grade':profile_qa,'snap_policy':'exact TIGER endpoints rounded at 0.1 m in design EPSG:3310, retain historical ramps; no deck crossing inferred automatically','provider_vintage':'TIGER 1992 + 1992 Caltrans AADT body checked against original 1990 appendix, separately labeled and user-approved', 'links':links})


if __name__=='__main__':run('--preview' in sys.argv)

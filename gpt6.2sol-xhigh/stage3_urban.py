"""Stage 3: three independent, evidence-weighted urban growth masks and design parcels."""
import json,math
from pathlib import Path
from heapq import heappush,heappop
from collections import defaultdict,Counter
import numpy as np
from scipy import ndimage as nd
from skimage.graph import MCP_Geometric
import rasterio
from shapely.geometry import LineString,Polygon,Point,shape
from shapely.ops import unary_union
from shapely import make_valid
from stage1 import X0,Y0,W,H,D,TX,NR,NC,TO_ALB,PATCH,design_to_source,source_to_design,feature,geo,js,polygons
from stage2_candidates import CITY,LIMITS,pop_tree,chain_samples,cell

TARGET={'bay':9.634,'desert':10.477,'basin':14.364}
SPACING={'bay':105,'desert':170,'basin':130}
XX,YY=np.meshgrid((np.arange(NC)+.5)*D,H-(np.arange(NR)+.5)*D)


def extract_polys(g, minimum=0):
    if g.geom_type=='Polygon':return [g] if g.area>minimum else []
    if hasattr(g,'geoms'):return [p for v in g.geoms for p in extract_polys(v,minimum)]
    return []


def length_maps():
    t=json.loads(Path('roads.geojson').read_text(encoding='utf8'))['features']; out={k:np.zeros((NR,NC),float) for k in CITY}; major=defaultdict(list); strip=[]; local=[]
    for f in t:
        p=f['properties']; k=p.get('patch')
        if k not in out:continue
        v=f['geometry']['coordinates']; c=chain_samples(v,9); m=(c[1:]+c[:-1])/2; w=np.linalg.norm(np.diff(c,axis=0),axis=1);i,j=cell(m); np.add.at(out[k],(i,j),w)
        if p.get('strip_axis'):strip.extend(c.tolist())
        if p['class']=='Interstate' or (p['class'] in ('US Highway','State Route') and p.get('cfcc') in ('A11','A15')):major[k].append(LineString(v))
    return out,major,np.array(strip)


def winsor(z,q=.91):
    return np.clip(z/max(1e-6,np.quantile(z[z>0],q)),0,1.7) if np.any(z>0) else z


def pop_density(k,mask,tree,pop):
    x,y=design_to_source(k,XX[mask],YY[mask]); dd,ix=tree.query(np.column_stack((x,y)),k=3)
    w=1/np.maximum(dd,60)**1.35; p=np.zeros((NR,NC));p[mask]=np.sum(pop[ix]*w,axis=1)/w.sum(1)
    return p


def good_cell(P,px,py, score=None):
    dd=np.hypot(XX-px,YY-py);dd[~P]=np.inf
    if score is not None:dd-=np.clip(score,0,6)*60
    assert np.isfinite(dd).any()
    return tuple(int(k) for k in np.unravel_index(dd.argmin(),dd.shape))


def grow(score,allowed,anchor,target):
    out=np.zeros(allowed.shape,bool); marked=np.zeros_like(out); heap=[]
    for r,c in anchor:
        assert allowed[r,c]
        if not marked[r,c]: marked[r,c]=True;heappush(heap,(-float(score[r,c]),r,c))
    want=int(round(target*1e6/D**2));count=0
    while heap and count<want:
        _,r,c=heappop(heap);out[r,c]=True;count+=1
        for rr,cc in ((r-1,c),(r+1,c),(r,c-1),(r,c+1)):
            if 0<=rr<NR and 0<=cc<NC and allowed[rr,cc] and not marked[rr,cc]:
                marked[rr,cc]=True;heappush(heap,(-float(score[rr,cc]),rr,cc))
    assert count==want,f'insufficient historically adjacent urban land: {count}/{want}'
    assert nd.label(out)[1]==1
    return out


def perimeter_site(k,allowed,urban_field):
    _,_,sx,sy,_,_,*_=PATCH[k]
    return good_cell(allowed,sx,sy,urban_field)


def area_stats(land_mask,m,den,pop):
    g=unary_union(polygons(m));a=g.area/1e6
    # Area moments report city elongation independently from its development score.
    ij=np.column_stack(np.where(m)); cov=np.cov(ij,rowvar=False);vals=np.linalg.eigvalsh(cov)
    return g,a,math.sqrt(vals[1]/vals[0]), {'mean_road_density_km_per_km2':float(den[m].mean()),'median_source_population_density_per_km2':float(np.median(pop[m]))}


def plot_attrs(g,city,layer,kind,n,fit):
    return feature(g,layer,city=city,id=f'{city.split()[0].lower()}-{kind}-{n:04d}',use=kind,area_km2=g.area/1e6,siting=fit)


def stage3():
    assert json.loads(Path('stage2-check.json').read_text(encoding='utf8'))['status']=='passed'
    with rasterio.open('dem.tif') as f:z=f.read(1)
    with rasterio.open('flow.tif') as f:lake=f.read(4)>0;sea=f.read(6)>0
    dry=~(lake|sea); nearsea=nd.distance_transform_edt(~sea)*D
    sg=nd.gaussian_filter(z,1);gy,gx=np.gradient(sg,D,D);slope=np.clip(np.hypot(gx,gy),0,.8)
    rng,high,strip=length_maps(); tree,pop=pop_tree()
    projected_plot=[]; report={}; keep={}; all_z=[]; cells=[]
    str_y=strip[:,1]-Y0; str_x=strip[:,0]-X0
    sel=(str_y>7950)&(str_y<11050)
    fit=np.polyfit(str_y[sel],str_x[sel],1);strip_dist=np.abs(XX-np.polyval(fit,YY))/math.sqrt(1+fit[0]**2)
    raw_baselines=json.loads(Path('scale-baseline.json').read_text(encoding='utf8'))['cities']
    for k,name in CITY.items():
        x,y,rx,ry=LIMITS[k]; st=np.hypot((XX-x)/rx,(YY-y)/ry)
        den=nd.gaussian_filter(rng[k],SPACING[k]/D)*1000/D**2
        p=pop_density(k,st<1.45,tree,pop)
        near=nd.distance_transform_edt(rng[k]==0)*D
        pr=winsor(np.log1p(p)); dr=winsor(den)
        core=dry&(st<1.40)&(near<=300)&(~np.logical_or.reduce(cells) if cells else True)
        if k=='bay':
            # Peninsular crescent with denser old urban terrace; leave cliff/high ridges lower-priority.
            score=3.0*dr+1.25*pr+1.05*np.clip(1.2-st,-1,1.2)-2.75*slope
            allow=core&(XX<6500)&(YY>5000); starts=[perimeter_site(k,allow,score)]
        elif k=='desert':
            # Casino/Strip front loads the axis; widen around existing cross avenues,
            # not symmetrically around a downtown polygon; preserve end-road tissues.
            score=2.2*dr+1.19*pr+2.2*np.exp(-strip_dist/550)-.42*st-2.0*slope
            # Fixed frontage depth prevents wide off-axis sprawl before measuring the silhouette.
            allow=dry&(st<1.49)&(near<=420)&(strip_dist<1375)&(YY>6740)&(YY<12230)&(~np.logical_or.reduce(cells) if cells else True)
            starts=[perimeter_site(k,allow,score)]
        else:
            # One high-density northern grid, one harbor-facing industrial belt.
            # Keep a road-supported continuous north-south corridor joining them.
            pp=good_cell(core&(YY<2800)&(YY>1090)&(XX>9200)&(XX<12700)&(nearsea<510),10870,1500,dr)
            px,py=XX[pp],YY[pp]
            harbor=dry&(np.abs(XX-px)<1080)&(YY<py+760)&(nearsea<560)&(near<330)
            belt=np.exp(-((XX-px)/950)**2-((YY-py)/1200)**2)
            score=2.85*dr+1.25*pr+1.55*belt+1.22*harbor-.57*st-2.38*slope
            allow=core&(YY<6550); anchor=perimeter_site(k,allow,score)
            assert allow[pp]
            costs=np.where(allow,1/np.maximum(.15,1.5+score),np.inf);sv=MCP_Geometric(costs,fully_connected=False); dd,_=sv.find_costs([anchor],ends=[pp],find_all_ends=False)
            assert np.isfinite(dd[pp]);starts=sv.traceback(pp)
        m=grow(score,allow,starts,TARGET[k]);cells.append(m)
        g,area,ell,aud=area_stats(dry,m,den,p)
        assert g.geom_type=='Polygon' and g.is_valid
        baseline=raw_baselines[name]['area_km2']; ratio=area/baseline
        assert abs(area/TARGET[k]-1)<=.05 and 2.5<=ratio<=4
        assert m.sum()==round(area*1e6/D**2) and not (m & ~dry).any()
        if k=='desert':assert ell>=1.35, (ell, int(allow.sum()), int(m.sum()))
        ident='urban-'+{'bay':'sf','basin':'ls','desert':'lv'}[k]; keep[k]=g
        report[k]=dict(city=name,target_km2=TARGET[k],as_built_km2=area,sa_zone_proxy_km2=baseline,multiplier=ratio,elongation_axis_ratio=ell,**aud)
        base=feature(g,'built_up',city=name,id=ident,area_km2=area,sa_zone_proxy_km2=baseline,multiplier=ratio,method='constrained growth from historic road density and 1990 population',use='gross_built_up',label_anchor_m=list(g.representative_point().coords[0]))
        all_z.append(base)
        if k=='bay':
            terrains={'hill_terraces':m&(slope>.125)&(near<125),'waterfront_blocks':m&(nearsea<140)&(slope<.15),'orthogonal_inner_blocks':m&(den>=np.quantile(den[m],.55))&(slope<=.125)&(nearsea>=140)}
            for kind,mask in terrains.items():
                for idx,p0 in enumerate(polygons(mask),1):
                    if p0.area>=16000:projected_plot.append(plot_attrs(p0,name,'urban_fabric',kind,idx,'1992 street kernel, shore and gradient classes'))
        if k=='desert':
            division=unary_union([l.buffer(6) for l in high[k]])
            used=Polygon();pcount=Counter()
            phi=np.array([fit[0],1.0]);phi/=np.linalg.norm(phi);cross=np.array([phi[1],-phi[0]])
            for j0 in range(7820,10841,245):
                axis=np.array([X0+np.polyval(fit,j0),Y0+j0])
                for side in (-1,1):
                    for kind,t0,t1,b in [('resort_superlot',33,146,94),('surface_parking',156,250,77)]:
                        v=axis+side*cross*t0; q=axis+side*cross*t1
                        f=Polygon([v-phi*b,v+phi*b,q+phi*b,q-phi*b]).intersection(g).difference(division).difference(used)
                        polys=sorted(extract_polys(make_valid(f),minimum=7500),key=lambda x:-x.area)
                        if not polys:continue
                        p0=polys[0];pcount[kind]+=1;used=used.union(p0)
                        projected_plot.append(plot_attrs(p0,name,'urban_parcel',kind,pcount[kind],'original Strip axis, axis-normal development envelope, clipped to terrain and highway clearance'))
            assert pcount['resort_superlot']>=7 and pcount['surface_parking']>=7
            report[k]['strip_frontage_parcels']=dict(pcount)
        if k=='basin':
            harborzone=unary_union(polygons(harbor&m)); hc=extract_polys(harborzone,minimum=23000)
            assert sum(t.area for t in hc)>=.31e6, [t.area for t in hc]
            for j,p0 in enumerate(hc,1):projected_plot.append(plot_attrs(p0,name,'urban_fabric','port_industrial',j,'southern dry shore, historic road access and continuous freight belt'))
            report[k]['port_industrial_km2']=sum(p0.area for p0 in hc)/1e6
            high1=[l.buffer(8,cap_style='round') for l in high[k] if l.intersects(g)]
            sliced=g.difference(unary_union(high1)).difference(harborzone)
            pieces=sorted(extract_polys(make_valid(sliced),minimum=18000),key=lambda p0:-p0.area)
            for j,p0 in enumerate(pieces[:20],1):projected_plot.append(plot_attrs(p0,name,'urban_fabric','freeway_separated_grid',j,'Los Santos 1992 limited-access rights of way cut the grid; shoreline factory district excluded'))
            assert len(pieces)>=3
            report[k]['freeway_grid_pieces']=len(pieces)
    assert not (sum(c.astype(int) for c in cells)>1).any()
    for k,g in keep.items():
        for u,b in keep.items():
            if u!=k:assert g.intersection(b).area<1e-5
    assert {'strip_frontage_parcels','port_industrial_km2'}.issubset(report['desert'].keys()|report['basin'].keys())
    assert sum(f['properties']['use']=='hill_terraces' for f in projected_plot)>=2
    geo('urban.geojson',all_z+projected_plot)
    js('stage3-check.json',{'stage':3,'status':'awaiting-gdml','city_metrics':report,'parcel_counts':dict(Counter(f['properties']['use'] for f in projected_plot)),'all_connected_and_nonoverlapping':True,'boundary_basis':'16m dry cells; source road length Gaussian, 1990 3-neighbor population, patch-specific suitability; no administrative polygon','gross_built_up_includes_street_space':True})
    print(json.dumps(report,indent=2))


if __name__=='__main__':stage3()

"""Stage 2: original 1992 county chains, period state-route controls, 1990 densities."""
from collections import defaultdict,Counter
import hashlib,csv, math,re
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from rasterio.transform import rowcol
from shapely.geometry import LineString
from stage1 import X0,Y0,W,H,D,TX,TO_ALB,PATCH,source_to_design
from stage2_tiger import iter_edges
from stage2_modern import modern_indexes,is_matched

CLASSES=['Interstate','US Highway','State Route','County Road','Local']
ORDER={x:i for i,x in enumerate(CLASSES)}
CITY={ 'bay':'San Fierro','basin':'Los Santos','desert':'Las Venturas'}
LIMITS={
 'bay':(4820,7500,2130,2300),
 'basin':(10070,4060,3360,3120),
 'desert':(12180,9370,1680,2960),
 'range':(4610,4050,2550,2200),
 'sierra':(7880,7950,3050,2300),
 'delta':(14320,5395,1650,1710),
}
BBOX={
 'bay':(-122.63,37.47,-122.16,37.98),
 'basin':(-118.61,33.72,-117.91,34.34),
 'desert':(-115.38,35.79,-114.91,36.43),
 'range':(-121.95,36.02,-121.34,36.48),
 'sierra':(-119.82,37.64,-119.1,38.13),
 'delta':(-122.03,37.92,-121.62,38.14),
}
COUNTIES={
 'bay':('06075','06081','06041','06001','06013'),
 'basin':('06037','06059','06111'), 'desert':('32003',),
 'range':('06053','06079'), 'sierra':('06043','06109','06039'), 'delta':('06013','06095','06077','06067'),
}
# Explicit aliases checked against the numbered route in the approved Caltrans control table.
ALIASES={
 'bay':{'bayshore freeway':('US Highway',101),'james lick frwy':('US Highway',101),'19th ave':('State Route',1),'park presidio blvd':('State Route',1),'golden gate bridge':('US Highway',101),'oakland bay bridge':('Interstate',80),'cabrillo hwy':('State Route',1),'skyline blvd':('State Route',35)},
 'basin':{'hollywood frwy':('US Highway',101),'santa ana frwy':('Interstate',5),'golden state frwy':('Interstate',5),'santa monica frwy':('Interstate',10),'san bernardino frwy':('Interstate',10),'harbor frwy':('Interstate',110),'pasadena frwy':('State Route',110),'long beach frwy':('Interstate',710),'san diego frwy':('Interstate',405),'artesia frwy':('State Route',91),'pomona frwy':('State Route',60),'glendale frwy':('State Route',2),'pacific coast hwy':('State Route',1),'terminal island frwy':('State Route',47),'foothill frwy':('Interstate',210)},
 'desert':{'oran k gragson hwy':('US Highway',95),'n oran k gragson hwy':('US Highway',95),'boulder hwy':('US Highway',93),'blue diamond road':('State Route',160)},
 'range':{'cabrillo hwy':('State Route',1),'carmel valley road':('County Road','G16'),'river road':('County Road','G17'),'arroyo seco road':('County Road','G16')},
 'sierra':{'tioga road':('State Route',120),'el portal road':('State Route',140),'big oak flat road':('State Route',120),'wawona road':('State Route',41)},
 'delta':{'river road':('State Route',160),'victory hwy':('State Route',4)},
}
CORE_NAMES={
 'bay':('market st','mission st','van ness','geary','california st','16th st','3rd st','lincoln way','ocean ave','sloat','sunset blvd','san jose ave','bayshore blvd','folsom st','stockton st','columbus ave','lombard st','embarcadero','great hwy','douglas st','polk st'),
 'basin':('figueroa','alameda','broadway','sunset blvd','wilshire','santa monica blvd','vermont ave','western ave','olympic blvd','florence ave','century blvd','imperial hwy','sepulveda','main st','manchester','long beach blvd','anaheim st','pacific ave','aviation blvd','slauson','washington blvd','e 1st st','e 4th st'),
 'desert':('las vegas blvd','sands ave','tropicana','flamingo','spring mountain','desert inn','sahara ave','charleston','fremont','paradise road','kowaliga','karen ave','harmon ave','russell road','kaval','industrial road','bonanza road'),
}


def controls():
    source=Path('stage2-caltrans-control.csv')
    if not source.exists():
        return None
    r=defaultdict(list)
    with source.open(encoding='utf-8-sig',newline='') as handle:
        for t in csv.DictReader(handle):
            r[t['patch'],int(t['route_number']),t['network']].append(t)
    return r


def pop_tree():
    with open('stage2-population.csv',encoding='utf8') as f: a=[r for r in csv.DictReader(f) if r['density_per_km2']]
    x,y=TO_ALB.transform([float(r['lon']) for r in a],[float(r['lat']) for r in a]); densities=np.array([float(r['density_per_km2']) for r in a]);return cKDTree(np.column_stack((x,y))),densities


def route(p,n,cfcc):
    if 'under construction' in n or '480' in n and p=='bay':return None
    for pattern,cl in [(r'^(?:[nsew] )?i-\s*(\d+)','Interstate'),(r'^u\.?s\.?\s*(?:hwy|rte|route)?\s*(\d+)','US Highway'),(r'^(?:state (?:hwy|rte|route|highway)|s\.?r\.?)\s*-?\s*(\d+)','State Route'),(r'^(?:county (?:hwy|road|rte|route)|co (?:hwy|road|rte))\s*([a-z0-9]+)','County Road')]:
        m=re.search(pattern,n)
        if m:
            q=int(m[1]) if m[1].isdigit() else m[1].upper()
            if (p=='basin' and cl=='Interstate' and q==105):return None
            if p=='desert' and q==515 and cl=='Interstate':return 'US Highway',95
            return cl,q
    return ALIASES.get(p,{}).get(n,('Local',None))


def metro_r(p,x,y):
    a,b,u,v=LIMITS[p]
    return float(np.hypot((x-X0-a)/u,(y-Y0-b)/v))


def hashpick(*n):
    return int.from_bytes(hashlib.blake2s('|'.join(str(x) for x in n).encode(),digest_size=4).digest(),'little')/2**32


def chain_samples(coords, spacing=7.0):
    v=np.asarray(coords,float); dist=np.linalg.norm(np.diff(v,axis=0),axis=1)
    cum=np.insert(np.cumsum(dist),0,0.); at=np.unique(np.r_[cum,np.linspace(0,cum[-1],max(2,int(math.ceil(cum[-1]/spacing))+1))]); return np.column_stack([np.interp(at,cum,v[:,i]) for i in range(2)])


def cell(coords):
    a=np.asarray(coords,float)
    return np.floor((Y0+H-a[:,1])/D).astype('int32'),np.floor((a[:,0]-X0)/D).astype('int32')


def acquire(dry,progress=True):
    """Return source candidates in design EPSG:3310, before graph pruning."""
    ctr=controls(); tree,pop=pop_tree(); modern=modern_indexes()
    out=[]; audit={}; has_control=ctr is not None
    for p in ('bay','basin','desert','range','sierra','delta'):
        stats=Counter(); seen=set(); rows=[]; g=COUNTIES[p]
        for raw in iter_edges(g,BBOX[p]):
            cf=raw['cfcc']; key=raw['tlid']; name=raw['name']; n=name.lower().strip()
            if key in seen or cf[:2] not in ('A1','A2','A3','A4','A6') or cf in ('A65','A61','A62','A64'): continue
            seen.add(key)
            classification=route(p,n,cf)
            if classification is None: continue
            cl,num=classification; provisional=False; evidence=[]
            if cl in CLASSES[:3] and p!='desert':
                evidence=(ctr or {}).get((p,num,cl),[])
                if not evidence:
                    if has_control: continue
                    provisional=True
            # Unidentified limited-access trunk lines are excluded, other than numbered access ramps.
            if cl=='Local' and cf[:2] in ('A1','A2') and ('frwy' in n or 'freeway' in n or not n): continue
            a=np.asarray(raw['coords'],float)
            mx,my=TO_ALB.transform(a[:,0],a[:,1]); x,y=source_to_design(p,mx,my)
            v=np.column_stack((x,y)); mid=v[len(v)//2] if len(v)>2 else np.mean(v,axis=0)
            r=metro_r(p,*mid); urban=p in CITY
            strip=p=='desert' and 'las vegas blvd' in n
            def is_anchor():
                return any(t in n for t in CORE_NAMES.get(p,[]))
            core=cl!='Local' or is_anchor()
            if r>(1.30 if core and urban else 1.02 if urban else 1.24): continue
            if not urban and cl=='Local' and (cf[:2]!='A3' or not n or hashpick(p,n)>.22):continue
            if any(lo < 0 or hi > nmax-1 for lo,hi,nmax in [(np.min(v[:,0])-X0,np.max(v[:,0])-X0,W),(np.min(v[:,1])-Y0,np.max(v[:,1])-Y0,H)]): continue
            points=[tuple(q) for i,q in enumerate(np.round(v,1)) if i==0 or np.any(q!=np.round(v[i-1],1))]
            if len(points)<2 or points[0]==points[-1]:continue
            sample=chain_samples(points); i,j=cell(sample)
            dry_track=dry[i,j]; bridge=False
            if not dry_track.all():
                # Named engineering crossings from the TIGER source can have intermediate piers at sea.
                local_x,local_y=mid-[X0,Y0]
                bridge=(p=='bay' and ((cl=='US Highway' and num==101 and 2600<local_x<4300 and 8800<local_y<10300) or (cl=='Interstate' and num==80 and 4840<local_x<7050 and 8320<local_y<10250)))
                if not bridge: continue
            dx,di=tree.query([float(np.mean(mx)),float(np.mean(my))],k=3)
            w=1/np.maximum(dx,60)**1.35
            density=float(np.sum(pop[di]*w)/np.sum(w))
            # Whole named streets survive together. A population-weighted target only ever
            # operates on historical candidates; low-density fringes have lower quotas.
            probability=(.095+.17*min(1.,math.sqrt(density/4800))) * (1-.34*max(0,r-.58))
            if p=='bay': probability*=1.37
            if p=='desert': probability*=max(.52,1-abs(mid[0]-X0-PATCH[p][2])/2700)
            if p=='basin': probability*=.93
            if not n: probability*=.29
            eligible=cl=='Local' and urban and cf!='A63' and not core and hashpick(p,n or key)<probability
            candidate77=bool(eligible and raw['county_fips'] in modern)
            match=is_matched(modern[raw['county_fips']],LineString(np.column_stack((mx,my)))) if candidate77 else None
            select=bool(core or (urban and cf=='A63' and hashpick(p,key)<.82) or (eligible and (match is not False or hashpick('historical-only',p,n)<.36)) or (not urban and cf[:2]=='A3'))
            stats['candidates']+=1
            if candidate77:stats['modern_candidates_evaluated']+=1
            if match:stats['modern_overlap_supported']+=1
            if select:stats['density_and_historic_selected']+=1
            if stats['candidates'] and provisional:stats['provisional_state_control_chains']+=1
            out.append(dict(coords=points,patch=p,city=CITY.get(p),name=name,cfcc=cf,tlid=key,county_fips=raw['county_fips'],
                      **{'class':cl},route_number=num,source='1992 Census TIGER/Line',structure_hint='bridge' if bridge else 'ramp' if cf=='A63' else None,
                      select=select,core=core,strip_axis=strip,relative_window_radius=r,pop_density_1990_per_km2=round(density,2),modern_corroboration=match,
                      source_control_pages=sorted({int(q['pdf_page']) for q in evidence}),provisional=provisional))
        audit[p]=dict(stats)
        if progress:print(p, len(out),stats,flush=True)
    return out,audit,has_control

"""Stage 4: separate candidate-table and review/placement commands; never stage-rendered."""
from pathlib import Path
from collections import Counter, defaultdict
import csv,json,math,re,sys,unicodedata,hashlib
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import distance_transform_edt,gaussian_filter
from shapely.geometry import Point,shape
from shapely.ops import unary_union
import rasterio
from stage1 import X0,Y0, W,H,NR,NC,D,TO_ALB,PATCH,source_to_design,TX,feature,geo,js
from stage2_candidates import chain_samples,CITY

FIELDS=['id','name','sa_name','real_analogue','lon','lat','status','status_source_url','status_source_kind','status_evidence','missions','visual','canon','fit_patch','required','design_hint']
FILES=['stage4-ls-candidates.json','stage4-sf-candidates.json','stage4-lv-candidates.json','stage4-extra-candidates.json']


def slug(s):
    return re.sub(r'[^a-z0-9]+','',unicodedata.normalize('NFKD',str(s)).lower())


def write_csv(path,rs,fields):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(rs)


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inputs():
    for k in FILES[:3]:assert Path(k).exists(),k
    rows=[]
    for k in FILES:
        if Path(k).exists():
            a=json.loads(Path(k).read_text(encoding='utf8'))
            rows.extend(a if isinstance(a,list) else a['candidates'])
    manifest=json.loads(Path('stage4-mission-manifest.json').read_text(encoding='utf8'))
    ms=manifest['missions']
    return rows,ms


def build_candidates():
    assert json.loads(Path('stage3-check.json').read_text(encoding='utf8'))['status']=='passed'
    rows,ms=inputs();keys=set(); late=[]
    titles={slug(t['title']):t['title'] for t in ms}; raw_names={}; unknown=set()
    for row in rows:
        assert all(k in row for k in FIELDS), (row.get('id'),[k for k in FIELDS if k not in row]); assert row['id'] not in keys;keys.add(row['id'])
        assert -180<=float(row['lon'])<=180 and -90<=float(row['lat'])<=90
        assert 1<=int(row['visual'])<=5 and 1<=int(row['canon'])<=5 and row['fit_patch'] in PATCH
        assert row['status'] in ('存在','已毁','未建','unsourced')
        if row['status']!='unsourced':
            assert re.match(r'^https?://',row['status_source_url']) and str(row['status_evidence']).strip() and str(row['status_source_kind']).strip(), row['id']
        # Cross-chapter source-manifest checks (not single-point substitutes for entire routes).
        extra={'ls-grove':['In the Beginning'],'sf-doherty-garage':['Highjack'],'extra-sf-ferry-range':['Highjack'],'sf-angel-pine':['N.O.E.'],'sf-red-county-races':['Vertical Bird'],'lv-four-dragons':['A Home in the Hills'],'lv-air-terminal':["Saint Mark's Bistro"]}
        row['missions']=list(row['missions'])+extra.get(row['id'],[])
        raw_names[row['id']]=list(row['missions'])
        row['missions']=[titles.get(slug(x),x) for x in dict.fromkeys(row['missions'])]
        unknown.update(x for x in row['missions'] if slug(x) not in titles)
        row['missions']=' | '.join(row['missions'])
    assert len(rows)>=40
    share=sum(r['status']=='unsourced' for r in rows)/len(rows)
    write_csv('landmark-candidates.csv',rows,FIELDS)
    g={'stage':4,'operation':'candidate_table_only','candidate_count':len(rows),'unsourced_count':sum(r['status']=='unsourced' for r in rows),'unsourced_ratio':share,'source_manifest_missions':len(ms),'unknown_mission_names':sorted(unknown),'table_sha256':digest('landmark-candidates.csv'),'by_status':dict(Counter(r['status'] for r in rows))}
    js('stage4-candidate-check.json',g);print(json.dumps(g,indent=2,ensure_ascii=False));
    if share>=.20:raise RuntimeError('candidate historical provenance below the <20% unsourced gate')


def load_support():
    with rasterio.open('dem.tif') as f:z=f.read(1)
    with rasterio.open('flow.tif') as f:dry=(f.read(4)==0)&(f.read(6)==0);sea=f.read(6)>0
    tg=json.loads(Path('urban.geojson').read_text(encoding='utf8'))['features']
    built={p['properties']['city']:shape(p['geometry']) for p in tg if p['properties']['layer']=='built_up'}
    landuse={k:unary_union([shape(p['geometry']) for p in tg if p['properties']['use']==k]) for k in ('port_industrial','resort_superlot','surface_parking')}
    direction={}; ranges=defaultdict(list); rangey=[]
    for f in json.loads(Path('roads.geojson').read_text(encoding='utf8'))['features']:
        pp=f['properties']; k=pp.get('patch'); c=f['geometry']['coordinates']; points=chain_samples(c,26)
        if k is not None:ranges[k].extend(points.tolist())
        rangey.extend(points.tolist())
    everywhere=np.asarray(rangey); trees={k:cKDTree(np.asarray(v)) for k,v in ranges.items() if v}; trees['all']=cKDTree(everywhere)
    oc=distance_transform_edt(~sea)*D;gz=np.hypot(*np.gradient(gaussian_filter(z,1.2),D,D))
    inland=distance_transform_edt(dry|sea)*D
    return z,dry,built,landuse,trees,oc,gz,inland


def default_design_anchor(p, hint, rng):
    if 'airfield' in hint or 'runway' in hint:
        if p=='desert':return 11900+rng*350,11400-rng*110
    if p=='range':return 5090+rng*500,4000+rng*300
    if p=='sierra':return 8400+rng*850,7560+rng*620
    if p=='delta':return 13960+rng*620,5100+rng*650
    return PATCH[p][2],PATCH[p][3]


def site(record,support,occupied):
    p=record['fit_patch']; hint=record['design_hint'].lower(); rng=int(slug(record['id']).encode().hex()[-6:],16)%997/997
    zz,dry,built,landuse,tree,oc,gz,inland=support
    fresh=record['id'] in ('lv-sherman-dam','extra-lv-valle')
    source=source_to_design(p,*TO_ALB.transform(float(record['lon']),float(record['lat'])))
    q0=np.asarray(source,dtype=float)
    port=bool(re.search(r'\b(port|docks?|harbo[u]?r)\b|工业带',hint)) and not bool(re.search(r'\b(airport|airfield)\b',hint)) and p=='basin'
    rural= fresh or p not in CITY or any(k in hint for k in ('outside','rural','desert air','mountain','quarry','desert','lake','countryside','farmland','restricted','military','乡郊','荒漠','山地'))
    if any(k in hint for k in ('off-map','off_map','liberty city outside','图外')):return None, {'origin_warp_m':list(q0),'relocation_m':None,'reason':'original story endpoint lies outside the state; the in-state departure and return are retained separately'}
    # All marker geometry is created at this stage, selected from dry network-supported cells.
    lx,ly=q0-np.array([X0,Y0]); minroad=tree.get(p,tree['all']); dm=minroad.query(q0)[0]
    if not ((0<lx<W and 0<ly<H) and dm<1700):
        x,y=default_design_anchor(p,hint,rng);q0=np.array([X0+x,Y0+y],float)
    if port:
        pp=landuse['port_industrial'].representative_point();q0=np.array(pp.coords[0])+np.array([-420+840*rng,70*(rng-.5)])
    if 'casino' in hint or 'strip' in hint or 'resort' in hint:
        if p=='desert' and not built[CITY[p]].buffer(350).covers(Point(*q0)):
            pp=landuse['resort_superlot'].representative_point();q0=np.array(pp.coords[0])+[60*(rng-.5),1000*(rng-.5)]
    # Candidate dry 16 m cells within an expanding window. Choose nearest with an explicit road-distance penalty.
    rad=2700 if not rural else 3600
    yc,xc=(int(t) for t in rasterio.transform.rowcol(TX,*q0)); i0,i1=max(0,yc-rad//D),min(NR,yc+rad//D+1);j0,j1=max(0,xc-rad//D),min(NC,xc+rad//D+1)
    b0=dry[i0:i1,j0:j1]; ri,ci=np.where(b0);ri+=i0;ci+=j0
    u=np.column_stack((X0+(ci+.5)*D,Y0+H-(ri+.5)*D))
    dst,ix=tree['all'].query(u); src_d=np.linalg.norm(u-q0,axis=1); sc=src_d+dst*(.40 if rural else .75)+np.maximum(gz[ri,ci]-.12,0)*280.
    maxdist=(680 if rural else 270)
    choices=np.flatnonzero(dst<maxdist)
    for k in choices[np.argsort(sc[choices],kind='stable')]:
        v=tuple(u[k]); vpoint=Point(*v)
        if port and not landuse['port_industrial'].covers(vpoint):continue
        if not port and not rural and p in CITY and not built[CITY[p]].covers(vpoint):continue
        if any(math.hypot(v[0]-a[0],v[1]-a[1])<44 for a in occupied):continue
        if fresh and inland[ri[k],ci[k]]>160:continue
        if not fresh and (port or re.search(r'\b(shore|beach|pier)\b',hint)) and oc[ri[k],ci[k]]>320:continue
        shifted=float(np.linalg.norm(u[k]-source))
        return v,{'origin_warp_m':list(source),'relocation_m':round(shifted,1),'road_proximity_m':round(float(dst[k]),1),'sea_distance_m':round(float(oc[ri[k],ci[k]]),1),'lake_distance_m':round(float(inland[ri[k],ci[k]]),1),'reason':'sited on dry Stage 1 land, adjacent to frozen road network and compatible city/shore zone'}
    return None, {'origin_warp_m':list(source),'relocation_m':None,'reason':'not compatible with prevalidated land, existing road access, district use, or label separation'}


def read_candidate():
    with open('landmark-candidates.csv',encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


def decide():
    _,missions=inputs(); cs=json.loads(Path('stage4-candidate-check.json').read_text(encoding='utf8'))
    assert cs['table_sha256']==digest('landmark-candidates.csv') and cs['unsourced_ratio']<.2
    c=read_candidate(); support=load_support(); id_to_m={slug(t['title']):t for t in missions}; occ=[]; ds=[]; fs=[]; includes=defaultdict(list)
    def sem_score(r):return bool(str(r['required']).lower() in ('true','1')),int(r['canon']),int(r['visual'])
    for r in sorted(c,key=lambda t:tuple(-int(x) for x in sem_score(t))+(t['id'],)):
        mandatory,canon,visual=sem_score(r); mm=[n.strip() for n in r['missions'].split('|') if n.strip()];
        required=mandatory or (any(slug(m) in id_to_m and bool(id_to_m[slug(m)].get('required',True)) for m in mm))
        point,plan=site(r,support,occ)
        fit=4 if plan['relocation_m'] is not None and plan['relocation_m']<=300 else 3 if plan['relocation_m'] is not None and plan['relocation_m']<=850 else 2 if point is not None else 1
        score=int(required)*1000+40*canon+6*visual+fit
        offmap=bool(re.search(r'off[-_]map|图外',r['design_hint'].lower()))
        if r['id']=='extra-liberty':
            fate='删除';why='将门前街道证据合并到 lv-marcos-bistro 的跨城剧情条目；重复候选不再作为第二个图外餐厅。'
        elif required and offmap:
            fate='保留图外';why='主线必需但原作地点不在州域：保留为离岛剧情索引，不把 Liberty City 地块复制到本州。'
        elif required and point is not None:
            fate='保留';why='原主线的启动点、目标或返回点仍需可达，优先于真实位置。'
        elif not required and r['status'] in ('未建','已毁'):
            fate='删除';why='非任务必需且 1992 年并未运营／已消失；不将实景错置进 1992 时间线。'
        elif not required and point and canon>=4 and visual>=3:
            fate='保留';why='不改变故事流，符合该区年代形态且在地图比例下有辨识度。'
        elif required and point is None:
            fate='待修';why='主线必需但未找到符合已落盘路网和陆域的数据位置。'
        else:
            fate='删除';why='非任务必需，扩展内容的世界观强度、辨识度或证据不足，避免加重标注密度。'
        decision={**r, 'mission_priority':int(required),'geo_fit_1_5':fit,'score':score,'decision':fate,'decision_reason':why+(' '+plan['reason'] if not point else ''),'design_x_m':point[0] if point is not None and fate=='保留' else '','design_y_m':point[1] if point is not None and fate=='保留' else '','relocation_m':plan['relocation_m'],'road_proximity_m':plan.get('road_proximity_m')};ds.append(decision)
        if fate in ('保留','保留图外'):
            for m in mm:
                if slug(m) in id_to_m: includes[slug(m)].append(r['id'])
        if fate=='保留':
            occ.append(point);props={**r,'visual':visual,'canon':canon,'required':required,'score':score,'relocation_m':plan['relocation_m'],'road_proximity_m':plan['road_proximity_m'],'sea_distance_m':plan['sea_distance_m'],'lake_distance_m':plan['lake_distance_m']};fs.append(feature(Point(*point),'landmark',**props))
    gaps=[];coverage=[]
    for t in missions:
        k=slug(t['title']); loci=includes.get(k,[]); must=t.get('required',True)
        coverage.append({'mission_id':t.get('id',k),'title':t['title'],'chapter':t.get('chapter',''),'required':must,'location_roles':json.dumps(t.get('location_roles',[]),ensure_ascii=False),'landmark_ids':' | '.join(loci),'source_url':t.get('source_url','')})
        if must and not loci:gaps.append(t['title'])
    fields=FIELDS+['mission_priority','geo_fit_1_5','score','decision','decision_reason','design_x_m','design_y_m','relocation_m','road_proximity_m']
    write_csv('landmark-decisions.csv',ds,fields)
    write_csv('mission-coverage.csv',coverage,['mission_id','title','chapter','required','location_roles','landmark_ids','source_url'])
    geo('landmarks.geojson',fs)
    summary={'stage':4,'status':'passed' if not gaps and not any(x['decision']=='待修' for x in ds) else 'review_missing_roles','candidate_count':len(c),'unsourced_ratio':cs['unsourced_ratio'],'mission_catalog_count':len(missions),'required_mission_gaps':gaps,'all_catalog_mission_gaps':[v['title'] for v in coverage if not v['landmark_ids']],'decisions':dict(Counter(v['decision'] for v in ds)),'mapped_landmarks':len(fs),'selection_priority':'1000×mission + 40×canon + 6×visual + 1×fit, sequential priority; 1992 unavailable optional sites excluded','placement_is_design_not_source':True}
    js('stage4-check.json',summary);print(json.dumps(summary,ensure_ascii=False,indent=2));
    if summary['status']!='passed':raise RuntimeError('unresolved required mission locations')


if __name__=='__main__':
    if '--candidates' in sys.argv:build_candidates()
    elif '--decide' in sys.argv:decide()
    else: raise SystemExit('Specify --candidates or --decide (in that order)')

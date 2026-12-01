"""Independently check candidates, decisions, missions, and landmark geometry."""
from stage4_review import *
from rasterio.transform import rowcol


def verify():
    _, ms=inputs(); rows=read_candidate()
    f=json.loads(Path('landmarks.geojson').read_text(encoding='utf8'))
    assert f['crs']['properties']['name']=='EPSG:3310'
    fs=f['features']
    with open('landmark-decisions.csv',encoding='utf-8-sig',newline='') as d:ds=list(csv.DictReader(d))
    with open('mission-coverage.csv', encoding='utf-8-sig',newline='') as d:cv=list(csv.DictReader(d))
    with rasterio.open('flow.tif') as d:dry=(d.read(4)==0)&(d.read(6)==0)
    ids={x['properties']['id'] for x in fs}; assert len(ids)==len(fs)
    keep={x['id'] for x in ds if x['decision']=='保留'}
    ext={x['id'] for x in ds if x['decision']=='保留图外'}
    assert keep==ids and len(ext)==1
    assert all(j['geometry']['type']=='Point' and dry[rowcol(TX,*j['geometry']['coordinates'])] for j in fs)
    assert len(cv)==len(ms)==105 and all(z['landmark_ids'] for z in cv)
    assert all(k in keep|ext for z in cv for k in z['landmark_ids'].split(' | '))
    assert len(rows)==len(ds) and {x['id'] for x in rows}=={x['id'] for x in ds}
    assert sum(x['status']=='unsourced' for x in rows)/len(rows)<.2
    roles=sum(len(z['location_roles']) for z in ms)
    key={'in-the-beginning','snail-trail','highjack','saint-marks-bistro','vertical-bird','end-of-the-line','wear-flowers-in-your-hair'}
    cross={z['title']:z['landmark_ids'].split(' | ') for z in cv if z['mission_id'] in key}
    assert any(ext.intersection(r['landmark_ids'].split(' | ')) for r in cv if 'Bistro' in r['title'])
    return {'catalog_rows':len(cv),'progression':sum(int(m['required']) for m in ms),'optional':sum(not m['required'] for m in ms),'recorded_location_roles':roles,'all_catalog_missions_link_to_retained_sites':True,'all_mapped_landmarks_on_dry_land':True,'cross_chapter_links':cross,'no_rejected_placements_on_map':True,'deleted':[(s['id'],s['sa_name']) for s in ds if s['decision']=='删除']}

if __name__=='__main__':print(json.dumps(verify(),ensure_ascii=False,indent=2))

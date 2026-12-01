"""Freeze Stage 5 display names keyed to the approved spatial objects only."""
import json,csv
from collections import Counter
from pathlib import Path
from shapely.geometry import shape
from stage1 import X0,Y0,js

RULES='''extra-junkyard|M|Verdant Meadows Salvage|2
extra-ls-santa-maria|R|Del Perro Yacht Harbor|3
ls-airport|K|LS International|3
ls-awards-theater|R|Cathay, Vinewood|2
ls-cemetery|K|Vinewood Cemetery|2
ls-crash-donut|M|Market Commercial Row|0
ls-factory|R|La Mesa Factory|3
ls-grove|M|Grove Street|4
ls-mansion|R|Richman · Dogg Estate|3
ls-motel|K|Jefferson Motel|1
ls-ocean-docks|R|Port of Los Santos|4
ls-sewer|M|Los Santos Floodway|1
ls-station|K|Unity Station|2
ls-venice|R|Vespucci Beach|3
lv-air-terminal|K|Venturas International|3
lv-arco-del-oeste|R|West Arch|2
lv-area-69|K|Area 69|4
lv-caligulas|K|Caligula’s Palace|3
lv-four-dragons|K|Four Dragons Casino|4
lv-las-brujas|K|Las Brujas|2
lv-quarry|K|Hunter Quarry|2
lv-strip|K|The Strip|4
lv-verdant-meadows|K|Verdant Meadows|4
sf-chemical-factory|R|Doherty Freight Works|2
sf-chiliad-witness|M|Mount Chiliad Trailhead|3
sf-chinatown-triads|M|Chinatown Courts|2
sf-easter-basin-docks|R|Port of San Fierro|3
sf-easter-bay-airport|K|Easter Bay Airport|3
sf-pier-69|K|Pier 69|4
sf-pleasure-domes|K|Pleasure Domes|2
extra-ls-market-station|R|Market Transit Station|3
extra-lv-valle|K|Valle Ocultado|2
extra-sf-naval-yard|R|Easter Bay Naval Yard|2
ls-burger-shot|K|Burger Shot|1
ls-food-drive-through|M|Rancho Food & Retail Row|0
ls-glen-park|K|Glen Park|2
ls-precinct|R|Downtown Precinct|1
ls-riot|M|South LS Transition Route|0
lv-abattoir|R|South Venturas Stockyards|1
lv-aldea-malvada|K|Aldea Malvada|1
lv-toreno-ranch|M|Tierra Robada Ranch|2
sf-angel-pine|M|Angel Pine|4
sf-catalina-cabin|M|Fern Ridge Cabin|1
sf-cranberry-station|K|Cranberry Station|3
sf-doherty-garage|K|Doherty Garage|4
sf-palomino-bank|K|Palomino Creek Bank|1
sf-police-helipad|M|Fierro Central Precinct|0
sf-red-county-races|M|Panopticon Junction|2
sf-truth-farm|M|Leafy Hollow Farm|2
sf-vank-hoff|K|Vank Hoff Hotel|0
extra-jefferson|M|Jefferson Alley|0
extra-sf-hospital|K|Fierro Medical Center|0
ls-big-smoke-house|R|Strawberry · Smoke House|0
ls-east-los-santos|M|La Mesa Street Fronts|1
ls-el-corona|R|Rancho · Cesar House|0
lv-chip-factory|R|Whitewood Works|1
lv-snake-farm|K|Snake Farm|1
sf-blueberry-liquor|M|Blueberry Crossroads|1
sf-dillimore-gasso|M|Dillimore Stop|2
sf-easter-basin-xoomer|M|Easter Basin Service|0
sf-montgomery-betting|M|Montgomery Arcade|0
sf-rs-haul|K|RS Haul|1
sf-survivalist-farm|M|Flint Farmstead|0
sf-zero-rc|K|Zero RC|1
extra-sf-kings|M|King’s Food Stop|0
ls-finale-bridge|M|Grove Street Overpass|1
extra-floodway|M|East LS Channel Access|0
extra-sf-ferry-range|M|Garver Bridge Access|2
ls-capitol|M|Blastin’ Fools Records|2
lv-green-goo-frt|M|Bone Basin Freight Access|1
lv-royal-casino|K|Royal Casino|1
sf-wang-cars|M|Wang Cars Motor Row|1
extra-dirt-race|M|Red County Ranch Circuit|1
ls-willowfield|R|Rancho Motor Row|2
lv-hospital|M|Venturas Medical Campus|1
lv-come-a-lot|K|Come-A-Lot|1
lv-sherman-dam|K|Sherman Dam|3
lv-visage|K|The Visage|1
lv-kacc|R|Venturas Aviation Fuel Depot|0
lv-planning-department|R|Venturas Planning Hall|0
ls-film-lot|R|Vinewood Backlot|2'''


def build():
    assert json.loads(Path('stage4-check.json').read_text(encoding='utf8'))['status']=='passed'
    t=json.loads(Path('landmarks.geojson').read_text(encoding='utf8'))['features']
    rules={s[0]:s[1:] for l in RULES.splitlines() if (s:=l.split('|'))}
    typ={'K':'旧名沿用','R':'HD 重命名','M':'街区／场地簇合并表达'}
    out={}
    for f in t:
        p=f['properties'];k=p['id'];mode,n,s=rules[k]
        out[k]={'label':n,'mode':typ[mode],'sa_original':p['sa_name'],'rank':int(s),'draw_priority':p['score'],'label_only':True}
    assert set(rules)==set(out) and len({r['label'] for r in out.values()})==len(out)
    with open('landmark-decisions.csv',encoding='utf-8-sig',newline='') as f:
        nonspatial={p['id']:{'decision':p['decision'],'name':p['sa_name'],'reason':p['decision_reason']} for p in csv.DictReader(f) if p['decision']!='保留'}
    terrain=json.loads(Path('terrain.geojson').read_text(encoding='utf8'))['features']
    section=shape(next(p['geometry'] for p in terrain if p['properties']['layer']=='inner_bay_section'))
    regions=[{'id':'san-fierro-bay','label':'SAN FIERRO BAY','xy':list(section.interpolate(.48,normalized=True).coords[0]),'kind':'water','source':'terrain inner bay section'},
      {'id':'pacific','label':'PACIFIC OCEAN','xy':[X0+6570,Y0+1240],'kind':'water','source':'flow ocean mask'},
      {'id':'red-county','label':'RED COUNTY','xy':[X0+6900,Y0+5900],'kind':'land','source':'Panopticon and cross-county corridor label'},
      {'id':'flint','label':'FLINT COUNTY','xy':[X0+5800,Y0+4050],'kind':'land','source':'Flint farmland and range land labels'},
      {'id':'senora','label':'GRAND SENORA BASIN','xy':[X0+14700,Y0+8100],'kind':'land','source':'desert DEM region label'},
      {'id':'delta','label':'TIERRA ROBADA DELTA','xy':[X0+15400,Y0+5810],'kind':'land','source':'existing Suisun watershed splice label'}]
    cities={}
    for f in json.loads(Path('urban.geojson').read_text(encoding='utf8'))['features']:
        a=f['properties'];
        if a['layer']=='built_up':cities[a['id']]={'label':a['city'],'xy':a['label_anchor_m'],'area_km2':a['area_km2']}
    assert len(cities)==3
    js('naming-labels.json',{'stage':5,'status':'passed','scope':'data-labels only; no new land or roads','projection':'EPSG:3310','landmark_names':out,'nonspatial_decisions':nonspatial,'cities':cities,'regional_typography':regions,'treatment_counts':dict(Counter(t['mode'] for t in out.values()))})
    print('Names keyed to approved spatial objects:',len(out),'Cities:',len(cities))

if __name__=='__main__':build()

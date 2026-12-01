"""Only symbolize validated Stage 1–5 geometries. 4200x3200, 4 m per SVG unit."""
import json,hashlib,math,base64
from pathlib import Path
from collections import defaultdict,Counter
from xml.sax.saxutils import escape,quoteattr
from lxml import etree

PX=4; WIDTH=4200; HEIGHT=3200; MIN_X=-280000; MAX_Y=-117200
SVG='http://www.w3.org/2000/svg'; INK='http://www.inkscape.org/namespaces/inkscape'
COLORS={0:'#d8d7b8',25:'#c6caa9',75:'#b6c09e',150:'#9da98e',280:'#a2a393',450:'#b4aa97',650:'#ccc0ab'}
WATER='#bfd4d7'; WATER_STROKE='#5c8290'; INK_DARK='#213e44'; FRAME='#4b6362'; CREAM='#f9f5e8'
ROAD={'Local':('#726e62',.66),'County Road':('#5b685e',1.7),'State Route':('#9a754a',2.15),'US Highway':('#a36b3f',2.9),'Interstate':('#963e39',3.65)}
CITY={'San Fierro':'#d6be9a','Los Santos':'#e0c2a0','Las Venturas':'#e5cba0'}
PLOTS={'hill_terraces':'#9c9d82','waterfront_blocks':'#a7a58c','orthogonal_inner_blocks':'#cfaf90','port_industrial':'#a49a78','freeway_separated_grid':'#caaf92','resort_superlot':'#b1a48b','surface_parking':'#eae0b9'}


def rd(p):return json.loads(Path(p).read_text(encoding='utf8'))
def checksum(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def xy(a):return ((a[0]-MIN_X)/PX,(MAX_Y-a[1])/PX)
def num(x):return ('%.2f'%x).rstrip('0').rstrip('.') or '0'
def at(a):return ' '.join(map(num,xy(a)))
def mkattr(name,value):return f' {name}='+quoteattr(str(value))


def line(p):return '' if not p else 'M'+at(p[0])+'L'+' '.join(at(c) for c in p[1:])


def path(g):
    t,c=g['type'],g['coordinates']
    if t=='LineString':return line(c)
    if t=='MultiLineString':return ''.join(line(p) for p in c)
    if t=='Polygon':return ''.join(line(p[:-1])+'Z' for p in c)
    if t=='MultiPolygon':return ''.join(line(p[:-1])+'Z' for a in c for p in a)
    raise ValueError(t)


def ptag(d, **style):return '<path d='+quoteattr(d)+''.join(mkattr(k.replace('_','-'),v) for k,v in style.items())+'/>' if d else ''
def rect(x,y,w,h,**opts):return '<rect'+''.join(mkattr(k.replace('_','-'),v) for k,v in dict(x=x,y=y,width=w,height=h,**opts).items())+'/>'
def text(x,y,s,size=27,fill=INK_DARK,**opts):return '<text'+''.join(mkattr(k.replace('_','-'),v) for k,v in dict(x=num(x),y=num(y),font_size=size,fill=fill,**opts).items())+'>'+escape(s)+'</text>'
def rule(x,y,a,b,**opts):return '<line'+''.join(mkattr(k.replace('_','-'),v) for k,v in dict(x1=num(x),y1=num(y),x2=num(a),y2=num(b),**opts).items())+'/>'
def ctag(x,y,r,**opts):return '<circle'+''.join(mkattr(k.replace('_','-'),v) for k,v in dict(cx=num(x),cy=num(y),r=r,**opts).items())+'/>'


def named_layer(gid,name,source=None):
    v=f'<g id="{gid}" inkscape:groupmode="layer" inkscape:label={quoteattr(name)}'
    if source: v+=f' data-source={quoteattr(source)} data-sha256="{checksum(source)}"'
    return v+'>'


def legend():
    a=[];x=110;y=2510;w=855;h=570
    a.extend([rect(x,y,w,h,fill='#f8f4e7',fill_opacity=.94,stroke='#70807a',stroke_width=2,rx=10),rect(x,y,w,9,fill='#355359'),text(x+34,y+59,'READING THE MAP',31,font_weight=700,letter_spacing=3), rule(x+34,y+78,x+w-34,y+78,stroke='#a7af9f',stroke_width=1.4)])
    a.append(text(x+34,y+121,'TRANSPORT',22,font_weight=700,letter_spacing=2));a.append(text(x+391,y+121,'ELEVATION  /  M',22,font_weight=700,letter_spacing=2))
    for k,(cl,(color,lw)) in enumerate(reversed(list(ROAD.items()))):
        yy=y+155+k*40;a.append(f'<g data-legend-road={quoteattr(cl)} data-stroke-color="{color}" data-stroke-width="{lw}">'+rule(x+40,yy,x+108,yy,stroke=color,stroke_width=lw,stroke_linecap='round')+text(x+129,yy+8,cl,24)+'</g>')
    for k,(lo,color) in enumerate(COLORS.items()):
        hi=list(COLORS.keys())[k+1] if k<len(COLORS)-1 else 900;yy=y+139+36*k
        a.append(f'<g data-legend-elev="{lo}">'+rect(x+394,yy,39,21,fill=color,stroke='#687567',stroke_width=.6)+text(x+448,yy+18,f'{lo}–{hi}',22)+'</g>')
    a.extend([rect(x+614,y+141,38,22,fill=WATER,stroke=WATER_STROKE,stroke_width=1.4),text(x+666,y+160,'Lake',22),rule(x+615,y+192,x+651,y+192,stroke='#428595',stroke_width=3),text(x+666,y+200,'River',22),ctag(x+634,y+233,8,fill='#245861',stroke=CREAM,stroke_width=2),text(x+666,y+241,'Story site',22),ctag(x+634,y+275,8,fill=CREAM,stroke='#8b604e',stroke_width=2.5,stroke_dasharray='3 2'),text(x+666,y+283,'Unverified',21),rect(x+613,y+300,39,22,fill=CITY['Los Santos'],stroke='#987e60',stroke_width=1.3),text(x+666,y+317,'Urban',22)])
    a.extend([rule(x+34,y+414,x+w-34,y+414,stroke='#a7af9f',stroke_width=1.2),text(x+35,y+449,'CALIFORNIA ALBERS  ·  GRID SCALE',20,font_weight=700,letter_spacing=1.7)])
    x0=x+37;y0=y+479;unit=1000/PX
    a.append(f'<g id="scale-bar" data-length-m="2000" data-width-px="{2*unit:g}">')
    for i in range(4):a.append(rect(x0+i*unit/2,y0,unit/2,13,fill=INK_DARK if i%2==0 else CREAM,stroke=INK_DARK,stroke_width=1.3))
    for (j,t) in [(0,'0'),(.5,'0.5'),(1,'1'),(2,'2 km')]:a.append(text(x0+unit*j,y0+40,t,22,text_anchor='middle'))
    a.append('</g>');a.append(text(x+609,y+493,'1 : 40,000',25,font_weight=700));a.append(text(x+608,y+528,'4 m / px',21,letter_spacing=1.3));return ''.join(a)


def stamp():
    a=[];x=3310;y=2710;w=770;h=370
    a.extend([rect(x,y,w,h,fill='#edf0e4',fill_opacity=.92,stroke='#6e8179',stroke_width=2,rx=10),rect(x,y,w,8,fill='#55736a'),text(x+34,y+65,'STATEWIDE ENGINEERING PLATE',26,font_weight=700,letter_spacing=1.9),rule(x+34,y+87,x+w-35,y+87,stroke='#9da89b')])
    vals=[('DRY LAND','111.75 km²'),('LONGEST AXIS','16.42 km'),('PROJECTION','EPSG:3310'),('RELIEF LIGHT','315° / 42°')]
    for i,(a0,b0) in enumerate(vals):yy=y+126+44*i;a.append(text(x+34,yy,a0,20,fill='#4d6663',font_weight=650,letter_spacing=1.2));a.append(text(x+369,yy,b0,26,font_weight=650))
    a.append(rule(x+34,y+290,x+w-35,y+290,stroke='#9da89b'));a.append(text(x+34,y+330,'1992 network · fictional HD continuity',23,fill='#3c5555'));return ''.join(a)


def tp():
    x=114;y=104
    return ''.join([rect(x,y,1100,340,fill='#eff1e8',fill_opacity=.93,stroke='#84948b',stroke_width=1.3,rx=8),rect(x,y,19,340,fill='#28494e'),text(x+62,y+63,'GEOGRAPHIC DESIGN LAB  /  SA—01',24,font_weight=700,letter_spacing=3.3),text(x+60,y+167,'SAN ANDREAS',94,font_weight=800,letter_spacing=2),rule(x+62,y+197,x+1035,y+197,stroke='#758984',stroke_width=1.6),text(x+62,y+240,'STATE ATLAS',38,font_weight=700,letter_spacing=4),text(x+63,y+292,'1992  ·  HD CONTINUITY STUDY',30,fill='#365852',letter_spacing=2.2,font_weight=600)])


def arrow():
    x=3953;y=153
    return f'<g id="north-arrow" data-orientation="grid north" data-tip-y="{y+54}" data-base-y="{y+196}">'+ctag(x,y+130,105,fill='#e8efe7',fill_opacity=.92,stroke='#718882',stroke_width=1.5)+text(x,y+40,'N',34,text_anchor='middle',font_weight=700)+f'<path d="M{x} {y+54} L{x-32} {y+196} L{x} {y+170} L{x+32} {y+196}Z" fill="#365359"/><path d="M{x} {y+54} L{x} {y+170} L{x+32} {y+196}Z" fill="#faf6e6" stroke="#365359" stroke-width="2"/>'+text(x,y+260,'GRID NORTH',18,text_anchor='middle',letter_spacing=1.7,font_weight=650)+'</g>'


def show_regions(o):
    t=[]
    for b in o['regional_typography']:
        x,y=xy(b['xy']);w=b['kind']=='water'
        t.append(text(x,y,b['label'],29 if not w else 38,fill='#41626a' if w else '#4a5b4e',text_anchor='middle',font_weight=700,letter_spacing=6 if w else 3.5,opacity=.82,class_='halo'))
    return ''.join(t)


def place_landmark_labels(features,names,cities,regions):
    fragments=[]; symbols=[]; n=0
    blocks=[(95,86,1230,468),(105,2500,975,3090),(3288,2690,4100,3095),(3825,122,4100,430)]
    city_labels=[]
    # Offset text in the graphic only; centers are Stage 3 feature properties.
    for k,c in cities.items():
        x,y=xy(c['xy']);ox,oy={'urban-sf':(-50,-98),'urban-ls':(112,-97),'urban-lv':(267,-104)}[k]
        a,b=x+ox,y+oy; size=53
        q=28+len(c['label'])*size*.29
        blocks.append((a-q,b-56,a+q,b+36));
        city_labels.append(f'<g data-label-for={quoteattr(k)}>'+text(a,b,c['label'].upper(),size,font_weight=800,text_anchor='middle',letter_spacing=2.2,class_='halo-city')+text(a,b+34,f"{c['area_km2']:.2f} KM² BUILT-UP",19,font_weight=700,letter_spacing=3,text_anchor='middle',class_='halo')+'</g>')
    for b in regions:
        x,y=xy(b['xy']);blocks.append((x-230,y-38,x+230,y+12))
    def overlaps(box):return any(a<box[2] and b<box[3] and c>box[0] and d>box[1] for a,b,c,d in blocks)
    nn=sorted(features,key=lambda f:(-names[f['properties']['id']]['rank'],-names[f['properties']['id']]['draw_priority'],f['properties']['id']))
    for f in nn:
        p=f['properties'];i=p['id'];desc=names[i];n0=desc['label'];x,y=xy(f['geometry']['coordinates']);rank=desc['rank'];un=p['status']=='unsourced';r=7.2 if rank>=3 else 4.1
        color='#8c5949' if un else '#23575c'
        if rank>=4 and not un:
            symbol=ptag(f'M{num(x)} {num(y-r-2)}L{num(x+r+1)} {num(y)} {num(x)} {num(y+r+2)} {num(x-r-1)} {num(y)}Z',fill=color,stroke=CREAM,stroke_width=2.0)
        else:symbol=ctag(x,y,r,fill=CREAM if un else color,stroke=color if un else CREAM,stroke_width=1.85,**({'stroke_dasharray':'2 3'} if un else {}))
        symbols.append(f'<g id="mark-{i}" data-stage4-id="{i}" data-center-x="{num(x)}" data-center-y="{num(y)}"><title>{escape(n0)} · {escape(p["sa_name"])} · 1992 donor: {escape(p["status"])}</title>{symbol}</g>')
        if (rank<2 or n>=34) and not(rank>=4 and n<39):continue
        c=29 if rank>=3 else 23; tw=max(47,len(n0)*c*.53+9); h=c*1.20
        for dx,dy,mode in [(24,-16,'start'),(-24,-16,'end'),(30,33,'start'),(-30,33,'end'),(49,-48,'start'),(-49,-48,'end'),(28,65,'start'),(-28,65,'end'),(72,-78,'start'),(-72,-78,'end')]:
            tx,ty=x+dx,y+dy; mx=tx if mode=='start' else tx-tw
            box=(mx-10,ty-h-6,mx+tw+11,ty+14)
            if min(box[:2])<=68 or box[2]>=WIDTH-69 or box[3]>=HEIGHT-68 or overlaps(box):continue
            blocks.append(box);n+=1
            leader=rule(x,y,tx-5 if mode=='start' else tx+5,ty-8,stroke='#5e7675',stroke_width=1.2,opacity=.66)
            fragments.append(f'<g data-label-for={quoteattr(i)}>'+leader+text(tx,ty,n0,c,text_anchor=mode,font_weight=700 if rank>=3 else 600,class_='halo')+'</g>');break
    return ''.join(symbols),''.join(fragments),''.join(city_labels),n


def run():
    for p in ['stage1-check.json','stage2-check.json','stage3-check.json','stage4-check.json','naming-labels.json']:
        assert rd(p)['status']=='passed',p
    ts,hs,us,rs,ls=[rd(f+'.geojson')['features'] for f in ('terrain','hydro','urban','roads','landmarks')]; ns=rd('naming-labels.json')
    z=[]; a=z.append
    a('<?xml version="1.0" encoding="UTF-8"?>')
    a(f'<svg xmlns="{SVG}" xmlns:inkscape="{INK}" xmlns:xlink="http://www.w3.org/1999/xlink" width="420mm" height="320mm" viewBox="0 0 4200 3200" role="img" aria-labelledby="map-title map-description">')
    a('<title id="map-title">San Andreas · State Atlas · 1992 HD continuity</title><desc id="map-description">Engineering and narrative design atlas. Projected in EPSG:3310 at 4 metres per pixel using verified elevation, hydrology, 1992 roads and mission locations. Not literal California geography.</desc>')
    a('<defs><linearGradient id="sea-wash" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#dce7e3"/><stop offset="1" stop-color="#c2d8d9"/></linearGradient><style>text{font-family:Bahnschrift,"Trebuchet MS",Arial,sans-serif}.halo,.halo-city{paint-order:stroke fill;stroke:#f6f2e5;stroke-width:7px;stroke-linejoin:round}.halo-city{stroke-width:10px}</style></defs>')
    a(named_layer('reference','Map ground and reference grid'));a(rect(0,0,4200,3200,fill='url(#sea-wash)'))
    for x in range(0,4201,500):a(rule(x,0,x,3200,stroke='#6e8c8d',stroke_width=1.2,opacity=.25,stroke_dasharray='7 9'))
    for y in range(0,3201,500):a(rule(0,y,4200,y,stroke='#6e8c8d',stroke_width=1.2,opacity=.25,stroke_dasharray='7 9'))
    a('</g>')
    a(named_layer('terrain','terrain.geojson','terrain.geojson'));a('<g id="elevation-bands" fill-rule="evenodd">'); by=defaultdict(list)
    for f in ts:by[f['properties']['layer']].append(f)
    a(ptag(''.join(path(f['geometry']) for f in by['land']),fill=COLORS[0],data_geo_feature_count=len(by['land'])))
    for lo,c in COLORS.items():
        items=[f for f in by['elevation_band'] if lo==f['properties']['min_elev_m']];a(ptag(''.join(path(f['geometry']) for f in items),fill=c,data_elevation_min_m=lo,data_geo_feature_count=len(items)))
    a('</g>');sh=base64.b64encode(Path('hillshade.png').read_bytes()).decode()
    a(f'<image id="hillshade" x="0" y="0" width="4200" height="3200" preserveAspectRatio="none" opacity="0.88" data-sha256="{checksum("hillshade.png")}" data-light-grid-azimuth="315" data-light-altitude="42" xlink:href="data:image/png;base64,{sh}"/>')
    a(ptag(''.join(path(f['geometry']) for f in by['coastline']),fill='none',stroke='#587981',stroke_width=2.4,stroke_linejoin='round',data_geo_feature_count=len(by['coastline'])))
    a(ptag(''.join(path(f['geometry']) for f in by['coastal_cliff']),fill='none',stroke='#6d6252',stroke_width=2.8,stroke_dasharray='6 3',data_geo_feature_count=len(by['coastal_cliff'])))
    a('</g>')
    a(named_layer('urban','urban.geojson','urban.geojson'));pc=defaultdict(list)
    for f in us:pc[f['properties']['use']].append(f)
    for f in pc['gross_built_up']:
        p=f['properties'];a(ptag(path(f['geometry']),fill=CITY[p['city']],fill_opacity=.57,fill_rule='evenodd',stroke='#a1835e',stroke_opacity=.86,stroke_width=1.6,data_urban_id=p['id']))
    for k,col in PLOTS.items():
        a(ptag(''.join(path(f['geometry']) for f in pc[k]),fill=col,fill_opacity=.55 if k in ('port_industrial','resort_superlot') else .34,fill_rule='evenodd',stroke='#948674' if 'lot' in k else 'none',stroke_width=.65,data_urban_use=k,data_geo_feature_count=len(pc[k])))
    a('</g>')
    a(named_layer('hydro','hydro.geojson','hydro.geojson'));water=defaultdict(list)
    for f in hs:water[f['properties']['layer']].append(f)
    a(ptag(''.join(path(f['geometry']) for f in water['lake']),fill=WATER,fill_rule='evenodd',stroke=WATER_STROKE,stroke_width=1.1,data_geo_feature_count=len(water['lake'])))
    for order,w in [(1,.83),(2,1.24),(3,1.66),(4,2.36)]:
        items=[f for f in water['river'] if f['properties']['stream_order']==order];a(ptag(''.join(path(f['geometry']) for f in items),fill='none',stroke='#3c8191',stroke_width=w,stroke_opacity=.85,stroke_linecap='round',stroke_linejoin='round',data_strahler=order,data_geo_feature_count=len(items)))
    a('</g>');a(named_layer('roads','roads.geojson','roads.geojson'))
    byroad=defaultdict(list)
    for f in rs:byroad[f['properties']['class']].append(f)
    for cl,(col,w) in ROAD.items():
        d=''.join(path(f['geometry']) for f in byroad[cl]);a(f'<g id="road-class-{cl.replace(" ","-").lower()}" data-road-class={quoteattr(cl)} data-geo-feature-count="{len(byroad[cl])}" data-stroke-width="{w}" data-stroke-color="{col}">')
        if cl!='Local':a(ptag(d,fill='none',stroke='#f3e9d5',stroke_width=w+1.5,stroke_linejoin='round',stroke_linecap='round',opacity=.8))
        a(ptag(d,fill='none',stroke=col,stroke_width=w,stroke_linejoin='round',stroke_linecap='round',opacity=.59 if cl=='Local' else .98));a('</g>')
    a('</g>')
    sym,labels,citytexts,printed=place_landmark_labels(ls,ns['landmark_names'],ns['cities'],ns['regional_typography'])
    a(named_layer('landmarks','landmarks.geojson','landmarks.geojson'));a(sym);a('</g>')
    a(named_layer('naming','naming-labels.json','naming-labels.json'));a(show_regions(ns).replace(' class-',' class'));a(labels.replace(' class-',' class'));a(citytexts.replace(' class-',' class'));a('</g>')
    a(named_layer('marginalia','Legend, grid north and scale'));a(tp());a(legend());a(stamp());a(arrow());a(rect(18,18,4164,3164,fill='none',stroke=FRAME,stroke_width=3));a('</g></svg>')
    Path('map.svg').write_text('\n'.join(z)+'\n',encoding='utf8')
    t=etree.parse('map.svg'); q=t.getroot(); assert q.tag==f'{{{SVG}}}svg';
    for k in ['terrain','hydro','urban','roads','landmarks','naming']:assert t.xpath(f'//*[@id="{k}"]')
    assert len(t.xpath('//*[@data-stage4-id]'))==len(ls)
    summary={'stage':6,'status':'passed','svg':'map.svg','svg_sha256':checksum('map.svg'),'reference_m_per_px':PX,'component_layers':['terrain','urban','hydro','roads','landmarks','naming'],'landmarks_symbols':len(ls),'landmark_text_labels':printed,'inputs':{k:checksum(k) for k in ['terrain.geojson','hydro.geojson','urban.geojson','roads.geojson','landmarks.geojson','naming-labels.json','hillshade.png']},'light_grid_azimuth_deg':315,'light_altitude_deg':42,'rule':'Draws existing geometry only; graphic labels, glyphs and legend are not new world objects.'}
    Path('stage6-check.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf8')
    print(json.dumps(summary,indent=2))

if __name__=='__main__':run()

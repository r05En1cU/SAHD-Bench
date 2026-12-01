"""Quantitative, DEM-derived coastal witness features used by Stage 1."""
import math
import numpy as np
from scipy import ndimage as nd
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union, linemerge
from stage1 import D,X0,Y0,H,NR,NC,PATCH,TO_ALB,feature,polygons,source_to_design


def project(lon,lat,k='bay'):
    return source_to_design(k,*TO_ALB.transform(lon,lat))


def cross(geom,k,lon,lat,angle,radius=5000,water=True):
    x,y=project(lon,lat,k)
    t=math.radians(angle)
    dx,dy=radius*math.cos(t),radius*math.sin(t)
    tran=LineString([(x-dx,y-dy),(x+dx,y+dy)])
    ss=tran.intersection(geom)
    ps=ss.geoms if hasattr(ss,'geoms') else [ss]
    ps=sorted((g for g in ps if g.geom_type=='LineString'),key=lambda g:(g.distance(Point(x,y)), -g.length))
    return ps[0] if ps else None


def indices(x,y):
    return int((Y0+H-y)//D),int((x-X0)//D)


def lines(g):
    if g.is_empty: return []
    if g.geom_type=='LineString': return [g]
    if hasattr(g,'geoms'): return [p for q in g.geoms for p in lines(q)]
    return []


def coast_fields(land, ocean_mask, z):
    land_p=unary_union(polygons(land)); oce=unary_union(polygons(ocean_mask))
    coast=land_p.boundary.intersection(oce.boundary)
    coast = linemerge(lines(coast))
    feats=[]; qa={}
    gate=cross(oce,'bay',-122.478,37.8197,104,3500)
    if gate is None: raise ValueError('No Golden Gate marine section')
    # Use a distinct surveyed cross-bay bearing so both endpoints actually hit dry coast.
    back=cross(oce,'bay',-122.407,37.820,140,4600)
    assert back.distance(gate)>600
    assert gate.length>120 and gate.length*1.3<back.length
    for g,k in [(gate,'bay_mouth_section'),(back,'inner_bay_section')]:
        assert land_p.boundary.distance(Point(g.coords[0]))<.1 and land_p.boundary.distance(Point(g.coords[-1]))<.1
        feats.append(feature(g,k,length_m=round(g.length,3),donor='Golden Gate / San Francisco Bay'))
    qa['bay']={'mouth_m':round(gate.length,2),'interior_m':round(back.length,2),'interior_to_mouth':round(back.length/gate.length,3)}
    # East and west ocean on opposite sides of two independent cross sections,
    # and their centers are joined by a continuously dry San Francisco headland axis.
    cuts=[]
    for lon,lat in [(-122.448,37.765),(-122.450,37.794)]:
        g=cross(land_p,'bay',lon,lat,14,3800)
        assert g is not None and g.length>450
        assert oce.boundary.distance(Point(g.coords[0]))<.1 and oce.boundary.distance(Point(g.coords[-1]))<.1
        cuts.append(g)
    tip=land_p.intersection(LineString([cuts[-1].interpolate(.5,normalized=True),Point(*project(-122.445,37.835))]))
    tip=sorted(lines(tip),key=lambda g:g.distance(cuts[-1]),reverse=False)[0]
    spine=LineString([*(g.interpolate(.5,normalized=True).coords[0] for g in cuts),tip.coords[-1]])
    assert land_p.covers(spine) and oce.boundary.distance(Point(spine.coords[-1]))<.1
    feats.extend(feature(g,'peninsula_section',length_m=round(g.length,1),donor='San Francisco Peninsula') for g in cuts)
    feats.append(feature(spine,'peninsula_axis',length_m=round(spine.length,1),donor='San Francisco Peninsula'))
    qa['peninsula']={'axis_m':round(spine.length,2),'cross_sections_m':[round(g.length,2) for g in cuts],'open_water_on_both_section_sides':True}
    # Cliff threshold: contiguous shoreline with >=18 m elevation on one of
    # the first two inland cells (<= 32 m from shore). Use the actual DEM, not slope art.
    hot=land & (nd.distance_transform_edt(~ocean_mask)*D<=2*D) & (z>=18)
    # Restrict witnesses to the coast derived from the real Marin Headlands
    # patch, rather than opportunistically tagging steep artificial edges.
    ctr=Point(*project(-122.523,37.823))
    hot_geom=unary_union(polygons(nd.binary_dilation(hot,iterations=1))).intersection(ctr.buffer(850))
    cl=lines(coast.intersection(hot_geom))
    if cl:
        cl=lines(linemerge(cl))
    faces=sorted((g for g in cl if g.length>=120),key=lambda g:g.length,reverse=True)[:4]
    assert faces, 'No field-verified cliff section'
    for g in faces: feats.append(feature(g,'coastal_cliff',length_m=round(g.length,2),min_relief_m=18,max_inland_sample_m=32,source='conditioned DEM'))
    qa['cliff']={'qualifying_segments_m':[round(g.length,2) for g in faces],'criterion':'18 m rise in first two inland samples (32 m)'}
    # Tidal delta is the warped real Suisun / Sacramento–San Joaquin waterway.
    # A cross-cut shows two distinct sea-connected distributary sections
    # and the depositional island/interfluve between them.
    cut=LineString([(X0+15220,Y0+4430),(X0+15220,Y0+5560)])
    branches=[g for g in lines(oce.intersection(cut)) if g.length>=45 and all(land_p.boundary.distance(Point(p))<.1 for p in [g.coords[0],g.coords[-1]])]
    branches.sort(key=lambda g:g.bounds[1])
    assert len(branches)>=2
    low,high=branches[0].bounds[3],branches[1].bounds[1]
    r0,c=indices(X0+15220,high-.5); r1,_=indices(X0+15220,low+.5)
    median=float(np.median(z[r0:r1+1,c][land[r0:r1+1,c]]))
    assert 0<median<25 and high-low>70
    for g in branches: feats.append(feature(g,'delta_distributary_section',length_m=round(g.length,2),donor='Suisun / Sacramento–San Joaquin Delta',tidal=True))
    qa['delta']={'distributary_widths_m':[round(g.length,2) for g in branches],'interfluve_width_m':round(high-low,2),'interfluve_median_elev_m':round(median,2),'all_branches_externally_sea_connected':True}
    return feats,qa,coast,land_p,oce

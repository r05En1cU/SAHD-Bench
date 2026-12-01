"""Stage 3: EPSG:3310 polygon plans as Geant4 GDML tessellated solids.

Requires Shapely >=2.1 / GEOS >=3.10. lxml enables the Geant4 XSD check.
By default only built_up is exported; --include-plots adds design polygon layers.
Z and materials are cartographic placeholders, not elevations or buildings.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import json
import math
from pathlib import Path
import tempfile
from urllib.error import URLError
from urllib.request import urlopen
import xml.etree.ElementTree as ET

import shapely
from shapely.geometry import Polygon, shape


CRS = 'EPSG:3310'
XSI = 'http://www.w3.org/2001/XMLSchema-instance'
SCHEMA_DIR = ('https://raw.githubusercontent.com/Geant4/geant4/v11.4.0/'
              'source/persistency/gdml/schema/')
XSD_FILES = ('gdml.xsd', 'gdml_core.xsd', 'gdml_define.xsd', 'gdml_materials.xsd',
             'gdml_solids.xsd', 'gdml_replicas.xsd', 'gdml_parameterised.xsd',
             'gdml_extensions.xsd')
LAYERS = ('built_up', 'urban_fabric', 'urban_parcel', 'parcel')
THICKNESS = 1.0                     # m; not physical building height
BAND_PITCH = 2.0                    # includes an air gap between the bands
G4_TOLERANCE = 1e-12                # Geant4 default kCarTolerance, converted to m
ET.register_namespace('xsi', XSI)


@dataclass
class Feature:
    index: int
    source_id: object
    props: dict
    geometry: object

    @property
    def layer(self):
        return self.props['layer']

    @property
    def label(self):
        return f'feature {self.index} (id={self.props.get("id", self.source_id)!r})'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def dump(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=True, allow_nan=False)


def polygon_parts(geometry):
    return (geometry,) if geometry.geom_type == 'Polygon' else tuple(geometry.geoms)


def ring_vertices(polygon):
    return {tuple(xy) for ring in (polygon.exterior, *polygon.interiors)
            for xy in ring.coords[:-1]}


def load_features(document, include_plots=False):
    require(isinstance(document, dict) and document.get('type') == 'FeatureCollection',
            'input must be a GeoJSON FeatureCollection')
    crs = document.get('crs')
    if crs is not None:
        require(isinstance(crs, dict) and isinstance(crs.get('properties'), dict),
                'invalid GeoJSON CRS declaration')
        name = str(crs['properties'].get('name', '')).upper()
        require(name in ('EPSG:3310', 'URN:OGC:DEF:CRS:EPSG::3310',
                         'HTTP://WWW.OPENGIS.NET/DEF/CRS/EPSG/0/3310'),
                f'expected {CRS}, input declares {name!r}')
    accepted = LAYERS if include_plots else LAYERS[:1]
    out = []
    require(isinstance(document.get('features'), list), 'missing GeoJSON features array')
    for index, item in enumerate(document['features']):
        require(isinstance(item, dict) and item.get('type') == 'Feature',
                f'item {index}: expected a GeoJSON Feature')
        props = item.get('properties') or {}
        require(isinstance(props, dict), f'feature {index}: expected an object for properties')
        if props.get('layer') not in accepted:
            continue
        raw = item.get('geometry')
        require(isinstance(raw, dict) and raw.get('type') in ('Polygon', 'MultiPolygon'),
                f'feature {index}: expected Polygon or MultiPolygon')
        # Never repair, snap or simplify an invalid geometry silently. Z/M are not used.
        geometry = shapely.force_2d(shape(raw))
        require(not geometry.is_empty and all(math.isfinite(v) for ring in shapely.get_coordinates(geometry)
                                               for v in ring),
                f'feature {index}: empty geometry or non-finite XY')
        require(geometry.is_valid and geometry.area > 0,
                f'feature {index}: invalid polygon ({shapely.is_valid_reason(geometry)})')
        out.append(Feature(index, item.get('id'), props, geometry))
    require(any(f.layer == 'built_up' for f in out), 'no built_up Polygon/MultiPolygon features')
    return out


def assign_bands(features):
    """Greedily color intersections so sibling daughter volumes do not overlap."""
    result = {}
    base = 0
    for layer in LAYERS:
        members = [f for f in features if f.layer == layer]
        if not members:
            continue
        tree = shapely.STRtree([f.geometry for f in members])
        for i, f in enumerate(members):
            blocked = {result[members[j].index]
                       for j in tree.query(f.geometry, predicate='intersects')
                       if j < i and f.geometry.relate_pattern(members[j].geometry, 'T********')}
            level = base
            while level in blocked:
                level += 1
            result[f.index] = level
        base = 1 + max(result[f.index] for f in members)
    return result


def pairs(vertices):
    return zip(vertices, (*vertices[1:], vertices[0]))


def mesh_boundary(triangles):
    """Compute directed cap boundary, cancelling opposite internal orientations."""
    seen = Counter(edge for tri in triangles for edge in pairs(tri))
    require(max(seen.values(), default=0) == 1, 'multiply used directed cap edge')
    return sorted((a, b) for a, b in seen if (b, a) not in seen)


def ccw_triangle(polygon):
    corners = tuple(tuple(p) for p in polygon.exterior.coords[:-1])
    require(len(corners) == 3 and polygon.area > 0, 'CDT emitted a degenerate triangle')
    return corners if polygon.exterior.is_ccw else (corners[0], corners[2], corners[1])


def mesh_groups(polygon):
    # Consecutive identical points carry no edge or additional boundary data.
    polygon = shapely.remove_repeated_points(polygon, tolerance=0.0)
    triangles = [ccw_triangle(t) for t in shapely.constrained_delaunay_triangles(polygon).geoms]
    require(triangles, 'CDT did not return facets')
    boundary = mesh_boundary(triangles)
    degree = Counter(v for edge in boundary for v in edge)
    if all(d == 2 for d in degree.values()):
        yield triangles, boundary
    else:
        # Valid OGC polygons can have a touching hole. Extruding its pinch in a
        # single solid would create a non-manifold vertical edge. Keep the exact
        # coverage as separate, face-adjacent triangular prisms in this case.
        for triangle in triangles:
            yield [triangle], list(pairs(triangle))


def number(v):
    return format(v, '.17g')


def position(parent, tag, xyz, **attrs):
    return ET.SubElement(parent, tag, unit='m', **attrs,
                         **{axis: number(v) for axis, v in zip('xyz', xyz)})


def auxiliary(parent, key, value, unit=None):
    el = ET.SubElement(parent, 'auxiliary', auxtype=key, auxvalue=str(value))
    if unit:
        el.set('auxunit', unit)


def material(parent, name, atomic_number, density, atomic_mass, state):
    element = ET.SubElement(parent, 'material', name=name, Z=str(atomic_number), state=state)
    ET.SubElement(element, 'D', value=density, unit='g/cm3')
    ET.SubElement(element, 'atom', value=atomic_mass, unit='g/mole')


def midpoint(lo, hi):
    return round(lo + (hi - lo) / 2)


def component_origin(coords, global_origin):
    # Prefer an origin close to the solid, but ensure reversible floating point
    # XY. Recover the component origin before adding local vertex coordinates.
    out = []
    for k in range(2):
        values = [v[k] for v in coords]
        for candidate in (midpoint(min(values), max(values)), global_origin[k], 0):
            if all((v - candidate) + candidate == v for v in values):
                out.append(candidate)
                break
    return tuple(out)


def build_gdml(features):
    require(hasattr(shapely, 'constrained_delaunay_triangles'),
            'Shapely >=2.1 with GEOS >=3.10 is required for constrained Delaunay triangulation')
    bounds = [f.geometry.bounds for f in features]
    xmin, ymin = min(b[0] for b in bounds), min(b[1] for b in bounds)
    xmax, ymax = max(b[2] for b in bounds), max(b[3] for b in bounds)
    ox, oy = midpoint(xmin, xmax), midpoint(ymin, ymax)
    bands = assign_bands(features)
    root = ET.Element('gdml', {f'{{{XSI}}}noNamespaceSchemaLocation': SCHEMA_DIR + XSD_FILES[0]})
    define = ET.SubElement(root, 'define')
    materials = ET.SubElement(root, 'materials')
    material(materials, 'GISWorldGas', 1, '1e-25', '1.01', 'gas')
    material(materials, 'GISPlanPlaceholder', 6, '1.0', '12.01', 'solid')
    solids = ET.SubElement(root, 'solids')
    half_extents = (max(abs(xmin - ox), abs(xmax - ox)) + 10,
                    max(abs(ymin - oy), abs(ymax - oy)) + 10,
                    BAND_PITCH * max(bands.values()) + THICKNESS / 2 + 10)
    ET.SubElement(solids, 'box', name='GISWorldBox', lunit='m',
                  **{a: number(2 * v) for a, v in zip('xyz', half_extents)})
    structure = ET.SubElement(root, 'structure')
    world = ET.Element('volume', name='GISWorld')
    ET.SubElement(world, 'materialref', ref='GISWorldGas')
    ET.SubElement(world, 'solidref', ref='GISWorldBox')

    for feature in features:
        for ci, polygon in enumerate(polygon_parts(feature.geometry)):
            try:
                for gi, (triangles, boundary) in enumerate(mesh_groups(polygon)):
                    tag = f'f{feature.index}_c{ci}_g{gi}'
                    vertices = sorted({v for t in triangles for v in t})
                    cx, cy = component_origin(vertices, (ox, oy))
                    solid = ET.SubElement(solids, 'tessellated', name=f'solid_{tag}')
                    volume = ET.SubElement(structure, 'volume', name=f'vol_{tag}')
                    ET.SubElement(volume, 'materialref', ref='GISPlanPlaceholder')
                    ET.SubElement(volume, 'solidref', ref=f'solid_{tag}')
                    auxiliary(volume, 'GISFeatureIndex', feature.index)
                    auxiliary(volume, 'GISComponentIndex', ci)
                    auxiliary(volume, 'GISFeatureId', dump(feature.source_id))
                    auxiliary(volume, 'GISPropertiesJSON', dump(feature.props))
                    placement = ET.SubElement(world, 'physvol', name=f'placement_{tag}')
                    ET.SubElement(placement, 'volumeref', ref=f'vol_{tag}')
                    position(placement, 'position', (cx - ox, cy - oy, bands[feature.index] * BAND_PITCH),
                             name=f'offset_{tag}')
                    names = {point: (f'v_{tag}_{i}_b', f'v_{tag}_{i}_t')
                             for i, point in enumerate(vertices)}
                    for (x, y), (bottom, top) in names.items():
                        position(define, 'position', (x - cx, y - cy, -THICKNESS / 2), name=bottom)
                        position(define, 'position', (x - cx, y - cy, THICKNESS / 2), name=top)

                    def facet(a, b, c):
                        ET.SubElement(solid, 'triangular', vertex1=a, vertex2=b, vertex3=c,
                                      type='ABSOLUTE')

                    for a, b, c in triangles:
                        facet(names[a][1], names[b][1], names[c][1])
                        facet(names[c][0], names[b][0], names[a][0])
                    for a, b in boundary:
                        # Cap interior is on the left of a -> b; sides face right.
                        facet(names[a][0], names[b][0], names[b][1])
                        facet(names[a][0], names[b][1], names[a][1])
            except (ValueError, shapely.errors.GEOSException) as exc:
                raise ValueError(f'{feature.label}, polygon {ci}: {exc}') from exc
    structure.append(world)
    info = ET.SubElement(root, 'userinfo')
    auxiliary(info, 'GISCRS', CRS)
    auxiliary(info, 'GISOffsetX', ox, 'm')
    auxiliary(info, 'GISOffsetY', oy, 'm')
    auxiliary(info, 'GISPlanThickness', number(THICKNESS), 'm')
    auxiliary(info, 'GISCoordinateRule', 'EPSG:3310 XY = global offset + placement XY + local vertex XY')
    auxiliary(info, 'GISZSemantics', 'cartographic plan bands; not terrain elevations or building heights')
    auxiliary(info, 'GISMaterialSemantics', 'placeholder materials; not simulation material assignments')
    setup = ET.SubElement(root, 'setup', name='Default', version='1.0')
    ET.SubElement(setup, 'world', ref='GISWorld')
    return ET.ElementTree(root)


def aux_values(element):
    return {v.get('auxtype'): v.get('auxvalue') for v in element.findall('auxiliary')}


def xyz(element):
    require(element.get('unit') == 'm', 'expected vertex and placement coordinates in metres')
    result = tuple(float(element.get(k)) for k in 'xyz')
    require(all(math.isfinite(v) for v in result), 'non-finite GDML position')
    return result


def cross(a, b, c):
    u = tuple(y - x for x, y in zip(a, b))
    v = tuple(y - x for x, y in zip(a, c))
    return (u[1]*v[2] - u[2]*v[1], u[2]*v[0] - u[0]*v[2], u[0]*v[1] - u[1]*v[0])


def read_solid(solid, vertices, xy_origin, half_thickness):
    top, bottom, sides, edges = [], [], [], Counter()
    zbottom, ztop = -half_thickness, half_thickness
    for facet in solid:
        require(facet.tag == 'triangular' and facet.get('type') == 'ABSOLUTE',
                'expected ABSOLUTE triangular tessellation facets')
        names = tuple(facet.attrib[f'vertex{i}'] for i in (1, 2, 3))
        pts = tuple(vertices[n] for n in names)
        a, b, c = pts
        lengths = [math.dist(p, q) for p, q in pairs(pts)]
        normal = cross(a, b, c)
        require(min(lengths) > G4_TOLERANCE and math.hypot(*normal) > G4_TOLERANCE * max(lengths),
                'facet too short or too narrow for the Geant4 default tolerance')
        edges.update(pairs(pts))
        z = {p[2] for p in pts}
        if z == {ztop}:
            require(normal[2] > 0, 'top facet not outward facing')
            top.append(tuple(p[:2] for p in pts))
        elif z == {zbottom}:
            require(normal[2] < 0, 'bottom facet not outward facing')
            bottom.append(tuple(p[:2] for p in pts))
        else:
            require(z == {zbottom, ztop} and len({p[:2] for p in pts}) == 2,
                    'side facet is not a vertical wall across the two caps')
            sides.append(pts)
    require(top and bottom and sides, 'missing one or more caps or side walls')
    require(all(n == edges.get((b, a)) == 1 for (a, b), n in edges.items()),
            'not an oriented watertight manifold tessellation')
    require(Counter(map(frozenset, top)) == Counter(map(frozenset, bottom)),
            'top and bottom caps differ in XY')
    boundary = mesh_boundary(top)
    require(all(d == 2 for d in Counter(v for edge in boundary for v in edge).values()),
            'non-manifold cap boundary')
    expected_sides = []
    for a, b in boundary:
        ab, at = (*a, zbottom), (*a, ztop)
        bb, bt = (*b, zbottom), (*b, ztop)
        expected_sides.extend((frozenset((ab, bb, bt)), frozenset((ab, bt, at))))
    require(Counter(map(frozenset, sides)) == Counter(expected_sides),
            'side walls disagree with cap boundary')
    polygons = [Polygon([(x + xy_origin[0], y + xy_origin[1]) for x, y in t]) for t in top]
    return polygons, len(solid)


def verify_gdml(path, features):
    """Recover every outline/hole from XML facets, not from saved GeoJSON metadata."""
    root = ET.parse(path).getroot()
    require(root.tag == 'gdml', 'not a GDML document')
    meta = aux_values(root.find('userinfo'))
    require(meta['GISCRS'] == CRS, 'incorrect GDML CRS metadata')
    origin = tuple(float(meta['GISOffset' + a]) for a in 'XY')
    thickness = float(meta['GISPlanThickness'])
    require(thickness == THICKNESS, 'incorrect extrusion thickness')
    vertices = {e.attrib['name']: xyz(e) for e in root.findall('define/position')}
    volumes = {e.attrib['name']: e for e in root.findall('structure/volume')}
    solids = {e.attrib['name']: e for e in root.findall('solids/tessellated')}
    world = volumes.pop(root.find('setup/world').attrib['ref'])
    box = root.find('solids/box')
    require(box.attrib['name'] == world.find('solidref').attrib['ref'] and box.get('lunit') == 'm',
            'missing or wrong world box')
    wx, wy, wz = [float(box.attrib[a]) / 2 for a in 'xyz']
    facets = Counter()
    by_component = defaultdict(list)
    features_by_index = {f.index: f for f in features}
    elevations = defaultdict(set)
    placement_count = 0
    for phys in world.findall('physvol'):
        placement_count += 1
        volume = volumes.pop(phys.find('volumeref').attrib['ref'])
        solid = solids.pop(volume.find('solidref').attrib['ref'])
        attrs = aux_values(volume)
        feature = features_by_index[int(attrs['GISFeatureIndex'])]
        ci = int(attrs['GISComponentIndex'])
        require(attrs['GISPropertiesJSON'] == dump(feature.props) and
                attrs['GISFeatureId'] == dump(feature.source_id), f'{feature.label}: incorrect properties')
        x, y, z = xyz(phys.find('position'))
        require(not any(e.tag not in ('volumeref', 'position') for e in phys), 'unexpected transform')
        elevations[feature.index].add(z)
        try:
            triangles, count = read_solid(solid, vertices, (origin[0] + x, origin[1] + y), thickness / 2)
        except ValueError as exc:
            raise ValueError(f'{feature.label}, polygon {ci}: {exc}') from exc
        for triangle in triangles:
            xmin, ymin, xmax, ymax = triangle.bounds
            require(max(abs(xmin-origin[0]), abs(xmax-origin[0])) < wx and
                    max(abs(ymin-origin[1]), abs(ymax-origin[1])) < wy and abs(z)+thickness/2 < wz,
                    f'{feature.label}: daughter volume does not fit inside world')
        by_component[feature.index, ci].extend(triangles)
        facets[feature.layer] += count
    require(not volumes and not solids, 'unplaced volume or unused tessellation')
    expected_bands = assign_bands(features)
    require(all(elevations[f.index] == {BAND_PITCH * expected_bands[f.index]} for f in features),
            'unexpected or overlapping Z placement assignments')
    stats = defaultdict(Counter)
    built_by_city = defaultdict(Counter)
    max_area_delta = 0.0
    for f in features:
        grouped = (stats[f.layer], built_by_city[str(f.props.get('city', 'unspecified'))]) if f.layer == 'built_up' else (stats[f.layer],)
        for row in grouped:
            row['features'] += 1
        for i, polygon in enumerate(polygon_parts(f.geometry)):
            caps = by_component.pop((f.index, i), [])
            require(caps, f'{f.label}: missing component {i}')
            recovered = shapely.coverage_union_all(caps)
            if not recovered.is_valid:
                # Coverage union can trace a self-touching ring around a pinch.
                recovered = shapely.union_all(caps)
            require(recovered.geom_type == 'Polygon' and recovered.is_valid and recovered.equals(polygon),
                    f'{f.label}: component {i} cap XY does not equal input polygon')
            require(len(recovered.interiors) == len(polygon.interiors),
                    f'{f.label}: component {i} recovered hole count differs')
            vertices_xy = {tuple(v) for p in caps for v in p.exterior.coords[:-1]}
            require(ring_vertices(polygon) <= vertices_xy,
                    f'{f.label}: component {i} lost source ring vertices')
            cap_area = math.fsum(p.area for p in caps)
            delta = abs(cap_area - polygon.area)
            max_area_delta = max(max_area_delta, delta)
            require(math.isclose(cap_area, polygon.area, rel_tol=1e-10, abs_tol=1e-8),
                    f'{f.label}: component {i} cap areas differ or overlap')
            for row in grouped:
                row['components'] += 1
                row['holes'] += len(recovered.interiors)
                row['area_m2'] += recovered.area
    require(not by_component, 'unexpected GIS feature components')
    return {'crs': CRS, 'offset_m': list(origin), 'thickness_m': thickness,
            'placements': placement_count, 'z_bands': len(set(expected_bands.values())),
            'facets': dict(facets), 'layers': {k: dict(v) for k, v in stats.items()},
            'area_basis': 'sum of recovered polygon areas, not union across different features',
            'built_up_by_city': {k: dict(v) for k, v in built_by_city.items()},
            'max_cap_area_difference_m2': max_area_delta, 'exact_xy_footprints': True,
            'watertight_oriented_tessellations': True}


def check_schema(path, custom_schema=None, required=False):
    """Validate against the pinned official Geant4 XSD (includes fetched in memory)."""
    try:
        from lxml import etree
    except ImportError:
        if required or custom_schema:
            raise ValueError('lxml is required for GDML schema validation') from None
        return {'status': 'unavailable', 'reason': 'lxml not installed'}

    parser = etree.XMLParser(resolve_entities=False, no_network=True)
    if custom_schema:
        source = str(custom_schema.resolve())
        xsd = etree.XMLSchema(etree.parse(source, parser))
    else:
        def fetch(name):
            with urlopen(SCHEMA_DIR + name, timeout=8) as response:
                return name, response.read(1_000_000)

        try:
            with ThreadPoolExecutor(max_workers=len(XSD_FILES)) as pool:
                schemas = dict(pool.map(fetch, XSD_FILES))
        except (URLError, OSError) as exc:
            if required:
                raise ValueError(f'official Geant4 schema unavailable: {exc}') from exc
            return {'status': 'unavailable', 'reason': str(exc), 'source': SCHEMA_DIR + XSD_FILES[0]}

        class Resolver(etree.Resolver):
            def resolve(self, url, pubid, context):
                name = url.removeprefix(SCHEMA_DIR)
                if name in schemas:
                    return self.resolve_string(schemas[name], context, base_url=SCHEMA_DIR + name)
                return None

        parser.resolvers.add(Resolver())
        source = SCHEMA_DIR + XSD_FILES[0]
        xsd = etree.XMLSchema(etree.fromstring(schemas[XSD_FILES[0]], parser, base_url=source))
    xsd.assertValid(etree.parse(str(path), etree.XMLParser(resolve_entities=False, no_network=True)))
    return {'status': 'passed', 'source': source}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('geojson', type=Path, help='EPSG:3310 urban polygons')
    parser.add_argument('gdml', type=Path, help='GDML destination, or existing input for --verify-only')
    parser.add_argument('--include-plots', action='store_true',
                        help='also include urban_fabric/urban_parcel/parcel in separate Z bands')
    parser.add_argument('--verify-only', action='store_true', help='read and verify an existing GDML; do not write')
    schema_group = parser.add_mutually_exclusive_group()
    schema_group.add_argument('--schema', type=Path, help='local official Geant4 gdml.xsd with adjacent includes')
    schema_group.add_argument('--skip-schema', action='store_true', help='skip XSD (still verify geometry)')
    schema_group.add_argument('--require-schema', action='store_true', help='fail if official XSD is inaccessible')
    args = parser.parse_args()

    def verify(path, features):
        result = verify_gdml(path, features)
        result['schema'] = ({'status': 'skipped'} if args.skip_schema else
                            check_schema(path, args.schema, args.require_schema))
        return result

    try:
        require(args.geojson.resolve() != args.gdml.resolve() and not (
            args.gdml.exists() and args.geojson.exists() and args.gdml.samefile(args.geojson)),
            'GeoJSON and GDML paths must differ')
        with args.geojson.open(encoding='utf-8-sig') as source:
            features = load_features(json.load(source), args.include_plots)
        if args.verify_only:
            result = verify(args.gdml, features)
        else:
            tree = build_gdml(features)
            ET.indent(tree, space='  ')
            # Only replace the destination after checked, serialized read-back.
            with tempfile.NamedTemporaryFile(dir=args.gdml.parent, suffix='.tmp', delete=False) as stream:
                temp = Path(stream.name)
            try:
                tree.write(temp, encoding='utf-8', xml_declaration=True)
                del tree
                result = verify(temp, features)
                temp.replace(args.gdml)
            finally:
                temp.unlink(missing_ok=True)
    except (OSError, ValueError, TypeError, KeyError, ET.ParseError, shapely.errors.GEOSException) as exc:
        parser.exit(1, f'GDML export/verification failed: {exc}\n')
    except Exception as exc:
        if type(exc).__module__ == 'lxml.etree':
            parser.exit(1, f'GDML schema validation failed: {exc}\n')
        raise
    print(json.dumps(result, indent=2, ensure_ascii=True, sort_keys=True))


if __name__ == '__main__':
    main()

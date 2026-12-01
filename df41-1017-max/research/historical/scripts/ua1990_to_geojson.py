#!/usr/bin/env python3
"""
ua1990_to_geojson.py -- Convert the U.S. Census Bureau 1990 Urbanized Area boundary
shapefile (PREVGENZ/ua/ua99_d90_shp.zip) to GeoJSON for use as a 1990 urban mask /
density-weighting mask in the GTA:SA HD map redesign.

Source: https://www2.census.gov/geo/tiger/PREVGENZ/ua/ua99_d90_shp.zip
  (census TIGER 'previous generation' urban-area boundary archive; d90 = digitised on
   1990 census geography). 396 unique 4-digit UA codes = the 1990 urbanized-area universe;
   names use 1990-era nomenclature (e.g. "Los Angeles, CA", "San Francisco--Oakland, CA").
   Shapefile has no .prj; coordinates are lon/lat (NAD83/WGS84-compatible for this purpose).

Outputs (under data/raw/historical/derived/):
  urbanized_areas_1990_national.geojson
  urbanized_areas_1990_CA_NV.geojson
  urbanized_areas_1990_CA_NV.csv  (UA code, name, parts, bounding box, approx area km2)

Stdlib only. ESRI shapefile (.shp/.dbf) parsing for polygon shape type 5/15/25.
"""
import csv, json, math, os, struct, zipfile

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
RAW = os.path.join(BASE, "data", "raw", "historical")
OUT = os.path.join(RAW, "derived")
os.makedirs(OUT, exist_ok=True)
ZIP = os.path.join(RAW, "PREVGENZ_ua", "ua99_d90_shp.zip")
EXTRACT = os.path.join(RAW, "urbanized_areas_1990")

def read_dbf(buf):
    nrec = struct.unpack_from("<I", buf, 4)[0]
    hlen = struct.unpack_from("<H", buf, 8)[0]
    rlen = struct.unpack_from("<H", buf, 10)[0]
    fields, off, p = [], 1, 32
    while p < hlen and buf[p] != 0x0D:
        name = buf[p:p+11].split(b"\x00")[0].decode("latin-1").strip()
        fields.append((name, off, buf[p+16]))
        off += buf[p+16]; p += 32
    rows = []
    for i in range(nrec):
        base = hlen + i * rlen
        if buf[base] == 0x2A:
            rows.append({})
            continue
        rows.append({n: buf[base+o:base+o+l].decode("latin-1").strip() for (n, o, l) in fields})
    return rows

def read_shp(buf):
    """return list of dicts: {bbox, parts:[[(x,y),...],...]}"""
    # file header: 100 bytes; big-endian file length at 24 bytes = 16-bit words
    pos = 100
    shapes = []
    while pos + 8 <= len(buf):
        rec_num, clen = struct.unpack_from(">ii", buf, pos)
        pos += 8
        content = buf[pos:pos+clen*2]
        pos += clen*2
        if len(content) < 4:
            continue
        stype = struct.unpack_from("<i", content, 0)[0]
        if stype == 0:  # null
            shapes.append({"bbox": None, "parts": []})
            continue
        bbox = struct.unpack_from("<4d", content, 4)
        numparts, numpoints = struct.unpack_from("<ii", content, 36)
        parts_off = 44
        points_off = 44 + 4*numparts
        parts = list(struct.unpack_from("<%di" % numparts, content, parts_off))
        pts = [struct.unpack_from("<2d", content, points_off + 16*i) for i in range(numpoints)]
        rings = []
        for k, start in enumerate(parts):
            end = parts[k+1] if k+1 < len(parts) else numpoints
            rings.append(pts[start:end])
        shapes.append({"bbox": bbox, "parts": rings})
    return shapes

def ring_area_km2(ring):
    """approximate geodesic area (km^2) via shoelace with cos(lat) scaling."""
    if len(ring) < 3:
        return 0.0
    lat0 = sum(p[1] for p in ring) / len(ring)
    kx = 111.320 * math.cos(math.radians(lat0))
    ky = 110.574
    s = 0.0
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]; x2, y2 = ring[(i+1) % n]
        s += (x1*kx) * (y2*ky) - (x2*kx) * (y1*ky)
    return abs(s) / 2.0

def main():
    with zipfile.ZipFile(ZIP) as z:
        names = z.namelist()
        base = [n for n in names if n.lower().endswith(".shp")][0][:-4]
        shp = z.read(base + ".shp")
        dbf = z.read(base + ".dbf")
        os.makedirs(EXTRACT, exist_ok=True)
        for ext in (".shp", ".shx", ".dbf"):
            fn = base + ext
            if fn in names:
                with open(os.path.join(EXTRACT, os.path.basename(fn)), "wb") as fh:
                    fh.write(z.read(fn))
    shapes = read_shp(shp)
    rows = read_dbf(dbf)
    assert len(shapes) == len(rows), (len(shapes), len(rows))
    print(f"shapefile parts: {len(shapes)}  dbf rows: {len(rows)}")

    # group parts by UA code
    by_ua = {}
    for sh, row in zip(shapes, rows):
        ua = row.get("UA", "") or ""
        name = row.get("NAME", "") or ""
        key = ua if ua else "__unassigned__"
        by_ua.setdefault(key, {"name": name, "rings": [], "bbox": None})
        ent = by_ua[key]
        if not ent["name"] and name: ent["name"] = name
        for ring in sh["parts"]:
            if len(ring) >= 4:
                ent["rings"].append([[round(x, 6), round(y, 6)] for (x, y) in ring])
        if sh["bbox"]:
            b = sh["bbox"]
            eb = ent["bbox"]
            ent["bbox"] = [b[0], b[1], b[2], b[3]] if eb is None else [min(eb[0],b[0]), min(eb[1],b[1]), max(eb[2],b[2]), max(eb[3],b[3])]
    print(f"unique UAs: {len(by_ua)}")

    features = []
    csvrows = []
    for ua, ent in sorted(by_ua.items()):
        if ua == "__unassigned__" or not ent["rings"]:
            continue
        # polygon geometry: if single ring -> Polygon else MultiPolygon (each ring standalone part;
        # simplify: put rings in one Polygon's coordinate array so even-odd fill handles holes)
        if len(ent["rings"]) == 1:
            geom = {"type": "Polygon", "coordinates": ent["rings"]}
        else:
            geom = {"type": "MultiPolygon", "coordinates": [[r] for r in ent["rings"]]}
        area = sum(ring_area_km2(r) for r in ent["rings"])
        b = ent["bbox"]
        feats = {"type": "Feature", "geometry": geom,
                 "properties": {"UA": ua, "NAME": ent["name"], "PARTS": len(ent["rings"]),
                                "bbox": [round(v,4) for v in b], "approx_area_km2": round(area, 2)}}
        features.append(feats)
        csvrows.append(dict(ua=ua, name=ent["name"], parts=len(ent["rings"]),
                            minlon=round(b[0],4), minlat=round(b[1],4), maxlon=round(b[2],4), maxlat=round(b[3],4),
                            approx_area_km2=round(area, 2)))
    fc = {"type": "FeatureCollection",
          "metadata": {"source": "US Census Bureau PREVGENZ/ua/ua99_d90_shp.zip (1990 urbanized areas, digitised on 1990 census geography)",
                       "retrieved_utc": "2026-12-01", "crs": "EPSG:4326 (shapefile has no .prj; lon/lat assumed)",
                       "note": "MultiPolygon features may contain outer rings and holes as separate polygon elements; render with even-odd/nonzero fill."},
          "features": features}
    with open(os.path.join(OUT, "urbanized_areas_1990_national.geojson"), "w") as fh:
        json.dump(fc, fh)
    # CA / NV subset (bounding boxes intersect either state or the study metro areas)
    boxes = [(-124.6,32.3,-114.0,42.2), (-120.2,34.9,-113.9,42.1),
             (-123.3,36.9,-121.1,38.7), (-119.1,33.2,-117.3,34.5), (-115.7,34.9,-113.9,36.7)]
    def intersects(b):
        return any(not (b[2] < x0 or b[0] > x1 or b[3] < y0 or b[1] > y1) for (x0,y0,x1,y1) in boxes)
    sub = [f for f in features if intersects(f["properties"]["bbox"])]
    with open(os.path.join(OUT, "urbanized_areas_1990_CA_NV.geojson"), "w") as fh:
        json.dump({"type": "FeatureCollection", "metadata": fc["metadata"], "features": sub}, fh)
    with open(os.path.join(OUT, "urbanized_areas_1990_CA_NV.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["ua","name","parts","minlon","minlat","maxlon","maxlat","approx_area_km2"])
        w.writeheader()
        for r in csvrows:
            if intersects([r["minlon"],r["minlat"],r["maxlon"],r["maxlat"]]): w.writerow(r)
    print(f"national features: {len(features)}  CA/NV subset: {len(sub)}")
    print("\nKey study-area UAs:")
    for r in csvrows:
        if r["ua"] in ("7360","7400","4480","4120","6780","6000","0487"):
            print(f"  UA {r['ua']} {r['name']:<34} parts={r['parts']:>2} area~{r['approx_area_km2']:>8.1f} km2 bbox=({r['minlon']},{r['minlat']},{r['maxlon']},{r['maxlat']})")

if __name__ == "__main__":
    main()

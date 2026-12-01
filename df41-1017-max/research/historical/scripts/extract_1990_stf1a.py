#!/usr/bin/env python3
"""
extract_1990_stf1a.py -- Parse 1990 Census Summary Tape File 1A (STF1A) dBASE files
from the U.S. Census Bureau's 1990 CD-ROM discs (CD90-1A) and emit tract /
block-group / place level population, land area and density for California and
Nevada (plus a study-area subset for the GTA:SA HD map redesign).

Source files (public domain, U.S. Census Bureau):
  https://www2.census.gov/census_1990/CD90_1A_9_2/  (Pacific Div. Vol 2: CA)
  https://www2.census.gov/census_1990/CD90_1A_8/    (Mountain Div: NV)
  stf1a0ss.dbf  = STF1A segment 0: 67 identification fields + P1-P10 tables
  Fields used:
    SUMLEV    summary level (040 state, 050 county, 140 tract/BNA, 150 block group, 160 place)
    CNTY      county FIPS, TRACTBNA tract/BNA, BLCKGR block group, PLACEFP place FIPS
    AREALAND  land area, THOUSANDTHS OF A SQUARE KILOMETER (implied decimal, fn.12)
    AREAWAT   water area, thousandths of a square kilometre
    POP100    total persons, 100% count (fn.18)
    P0010001  Persons (table P1, cell 1) -- equals POP100
    INTPTLAT/INTPTLNG  internal point, degrees with implied 6 decimals + hemisphere sign (fn.16/17)

Stdlib only; dBase III format (header + fixed-length records) parsed directly.
"""
import csv, json, os, struct, sys

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
RAW = os.path.join(BASE, "data", "raw", "historical")
OUT = os.path.join(RAW, "derived")
os.makedirs(OUT, exist_ok=True)

STATE_INFO = {
    "06": ("CA", "California", os.path.join(RAW, "CD90_1A_9_2", "stf1a0ca.dbf")),
    "32": ("NV", "Nevada",     os.path.join(RAW, "CD90_1A_8",   "stf1a0nv.dbf")),
}
STUDY_COUNTIES = {
    "06": {"001": "Alameda", "013": "Contra Costa", "037": "Los Angeles", "041": "Marin",
           "059": "Orange", "075": "San Francisco", "081": "San Mateo", "085": "Santa Clara"},
    "32": {"003": "Clark"},
}

def read_dbf_header(buf):
    nrec = struct.unpack_from("<I", buf, 4)[0]
    hlen = struct.unpack_from("<H", buf, 8)[0]
    rlen = struct.unpack_from("<H", buf, 10)[0]
    fields, off = {}, 1
    p = 32
    while p < hlen and buf[p] != 0x0D:
        name = buf[p:p+11].split(b"\x00")[0].decode("latin1").strip()
        flen = buf[p+16]
        fields[name] = (off, flen)
        off += flen
        p += 32
    return nrec, hlen, rlen, fields

def get(buf, base, fields, name):
    off, ln = fields[name]
    return buf[base+off:base+off+ln].decode("latin1").strip()

def num(buf, base, fields, name):
    s = get(buf, base, fields, name).replace(" ", "")
    if not s:
        return 0
    try:
        return int(s)
    except ValueError:
        return 0

def point(v, ndigits):
    if not v:
        return None
    sign = -1.0 if v[0] == "-" else 1.0
    digits = v[1:]
    if not digits.isdigit():
        return None
    return sign * int(digits) / 10**ndigits

def iter_records(buf, nrec, hlen, rlen):
    for i in range(nrec):
        base = hlen + i * rlen
        if buf[base] == 0x2A:  # deleted
            continue
        yield base

def extract_state(state_fips, abbr, state_name, dbf_path):
    with open(dbf_path, "rb") as fh:
        buf = fh.read()
    nrec, hlen, rlen, fields = read_dbf_header(buf)
    counties, tracts, bgs, places = [], [], [], []
    for base in iter_records(buf, nrec, hlen, rlen):
        sumlev = get(buf, base, fields, "SUMLEV")
        cnty = get(buf, base, fields, "CNTY")
        tract = get(buf, base, fields, "TRACTBNA")
        bg = get(buf, base, fields, "BLCKGR")
        pop = num(buf, base, fields, "POP100")
        pop_p1 = num(buf, base, fields, "P0010001")
        hu = num(buf, base, fields, "HU100")
        land = num(buf, base, fields, "AREALAND")   # thousandths of km2
        water = num(buf, base, fields, "AREAWAT")
        lat = point(get(buf, base, fields, "INTPTLAT"), 6)
        lon = point(get(buf, base, fields, "INTPTLNG"), 6)
        name = get(buf, base, fields, "ANPSADPI")
        row = dict(state_fips=state_fips, state=abbr, county_fips=cnty, sumlev=sumlev,
                   name=name, pop_1990=pop, hu_1990=hu, pop_P0010001=pop_p1,
                   land_sqkm=round(land/1000.0, 6), water_sqkm=round(water/1000.0, 6),
                   lat=lat, lon=lon)
        row["density_per_sqkm"] = round(pop / (land/1000.0), 2) if land > 0 else None
        row["density_per_sqmi"] = round(row["density_per_sqkm"] * 2.589988, 2) if row["density_per_sqkm"] is not None else None
        if sumlev == "050":
            row["county_name"] = name
            counties.append(row)
        elif sumlev == "140":
            row["tract"] = tract; tracts.append(row)
        elif sumlev == "150":
            row["tract"] = tract; row["block_group"] = bg; bgs.append(row)
        elif sumlev == "160":
            row["place_fp"] = get(buf, base, fields, "PLACEFP"); places.append(row)
    return counties, tracts, bgs, places

BASE_COLS = ["state_fips","state","county_fips","county_name","tract","block_group","name",
             "pop_1990","hu_1990","land_sqkm","water_sqkm","density_per_sqkm","density_per_sqmi","lat","lon"]

def write_csv(path, rows, cols):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)

def write_geojson_points(path, rows, props):
    feats = []
    for r in rows:
        if r.get("lat") is None or r.get("lon") is None:
            continue
        feats.append({"type": "Feature",
                      "geometry": {"type": "Point", "coordinates": [r["lon"], r["lat"]]},
                      "properties": {k: r.get(k) for k in props}})
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"type": "FeatureCollection",
                   "metadata": {"source": "US Census Bureau 1990 STF1A (CD90-1A) dBASE; internal points from INTPTLAT/INTPTLNG",
                                "crs": "EPSG:4326"},
                   "features": feats}, fh)

def main():
    all_counties, all_tracts, all_bgs, all_places = [], [], [], []
    for sfips, (abbr, sname, dbf) in STATE_INFO.items():
        print(f"reading {sname}: {dbf}", file=sys.stderr)
        counties, tracts, bgs, places = extract_state(sfips, abbr, sname, dbf)
        cname = {c["county_fips"]: c["name"] for c in counties}
        for r in tracts + bgs + places:
            r["county_name"] = cname.get(r["county_fips"], "")
        print(f"  {sname}: {len(counties)} counties, {len(tracts)} tracts/BNAs, {len(bgs)} block groups, {len(places)} places", file=sys.stderr)
        print(f"  state pop={sum(c['pop_1990'] for c in counties)}", file=sys.stderr)
        # validation vs. tract & bg totals
        st = sum(c["pop_1990"] for c in counties)
        tt = sum(t["pop_1990"] for t in tracts)
        bt = sum(b["pop_1990"] for b in bgs)
        print(f"  sum(tracts)={tt}  sum(blockgroups)={bt}  (delta vs state: {tt-st:+d} / {bt-st:+d})", file=sys.stderr)
        all_counties += counties; all_tracts += tracts; all_bgs += bgs; all_places += places
        write_csv(os.path.join(OUT, f"census1990_stf1a_{abbr}_tracts.csv"), tracts, BASE_COLS)
        write_csv(os.path.join(OUT, f"census1990_stf1a_{abbr}_blockgroups.csv"), bgs, BASE_COLS)
        write_geojson_points(os.path.join(OUT, f"census1990_stf1a_{abbr}_tract_density_points.geojson"), tracts,
                             ["state","county_fips","county_name","tract","name","pop_1990","land_sqkm","density_per_sqkm","density_per_sqmi"])
        write_geojson_points(os.path.join(OUT, f"census1990_stf1a_{abbr}_blockgroup_density_points.geojson"), bgs,
                             ["state","county_fips","county_name","tract","block_group","pop_1990","land_sqkm","density_per_sqkm","density_per_sqmi"])
    write_csv(os.path.join(OUT, "census1990_stf1a_counties_CA_NV.csv"), all_counties, BASE_COLS)
    write_csv(os.path.join(OUT, "census1990_stf1a_places_CA_NV.csv"), all_places, BASE_COLS + ["place_fp"])

    # ---- study area subset: SF Bay Area (8 CA counties) + LA basin (LA, Orange) + Las Vegas Valley (Clark NV)
    study_t = [r for r in all_tracts if r["county_fips"] in STUDY_COUNTIES[r["state_fips"]]]
    study_b = [r for r in all_bgs if r["county_fips"] in STUDY_COUNTIES[r["state_fips"]]]
    study_c = [r for r in all_counties if r["county_fips"] in STUDY_COUNTIES[r["state_fips"]]]
    study_p = [r for r in all_places if r["state_fips"] in ("06","32")]
    write_csv(os.path.join(OUT, "studyarea_1990_tract_density.csv"), study_t, BASE_COLS)
    write_csv(os.path.join(OUT, "studyarea_1990_blockgroup_density.csv"), study_b, BASE_COLS)
    write_geojson_points(os.path.join(OUT, "studyarea_1990_blockgroup_density_points.geojson"), study_b,
                         ["state","county_fips","county_name","tract","block_group","pop_1990","land_sqkm","density_per_sqkm"])
    write_geojson_points(os.path.join(OUT, "studyarea_1990_tract_density_points.geojson"), study_t,
                         ["state","county_fips","county_name","tract","pop_1990","land_sqkm","density_per_sqkm"])
    print("\nSTUDY AREA (Bay Area 8 CA counties + LA + Orange + Clark NV):", file=sys.stderr)
    for c in sorted(study_c, key=lambda x: -x["pop_1990"]):
        print(f"  {c['state']}-{c['county_fips']} {c['county_name']:<22} pop={c['pop_1990']:>9,}  land={c['land_sqkm']:>8.1f} km2  density={c['density_per_sqkm']:>7.1f}/km2  tracts={sum(1 for t in study_t if t['county_fips']==c['county_fips'] and t['state_fips']==c['state_fips'])}", file=sys.stderr)
    print(f"  TOTAL pop={sum(c['pop_1990'] for c in study_c):,}  tracts={len(study_t)}  blockgroups={len(study_b)}", file=sys.stderr)
    # top-density block groups sanity check
    top = sorted([r for r in study_b if r["density_per_sqkm"]], key=lambda r: -r["density_per_sqkm"])[:8]
    print("\nTop-density study-area block groups (sanity check):", file=sys.stderr)
    for r in top:
        print(f"  {r['state']}-{r['county_fips']}-{r['tract']}-{r['block_group']} pop={r['pop_1990']} land={r['land_sqkm']} km2 dens={r['density_per_sqkm']}/km2", file=sys.stderr)

if __name__ == "__main__":
    main()

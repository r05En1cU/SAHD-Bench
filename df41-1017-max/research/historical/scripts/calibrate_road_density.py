#!/usr/bin/env python3
"""
calibrate_road_density.py -- Calibrate 1990-density-weighted sparsification thresholds
against the actual TIGER/Line 1992 road network.

Reads the TIGER 1992 county zips already in data/raw/tiger1992/ (Record Type 1 files are
named TGRssccc.F51; layout per https://www2.census.gov/geo/tiger/TIGER1992/Documentation/CHAPTER6.txt)
and the 1990 block-group density table from extract_1990_stf1a.py, then reports:
  * total road km by CFCC group x 1990 density bin, per county
  * the retention that the *proposed* sparsification policy would achieve per county
  * a calibration CSV for the map builder.

Output: data/raw/historical/derived/road_length_by_cfcc_density_1992tiger.csv
"""
import csv, math, os, struct, zipfile

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
RAW = os.path.join(BASE, "data", "raw", "historical")
TIGER = os.path.join(BASE, "data", "raw", "tiger1992")
OUT = os.path.join(RAW, "derived")
os.makedirs(OUT, exist_ok=True)

COUNTIES = {
    ("06", "001"): os.path.join(TIGER, "06001.zip"),
    ("06", "037"): os.path.join(TIGER, "06037.zip"),
    ("06", "075"): os.path.join(TIGER, "06075.zip"),
    ("32", "003"): os.path.join(TIGER, "32003.zip"),
}
COUNTY_NAMES = {("06","001"):"Alameda CA", ("06","037"):"Los Angeles CA", ("06","075"):"San Francisco CA", ("32","003"):"Clark NV"}

def load_bg_density():
    """(state, county, tract_str, bg_digit) -> density_per_sqkm"""
    table = {}
    src = os.path.join(RAW, "derived", "studyarea_1990_blockgroup_density.csv")
    with open(src, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            key = (r["state_fips"], r["county_fips"], r["tract"].strip(), r["block_group"].strip())
            try:
                table[key] = float(r["density_per_sqkm"]) if r["density_per_sqkm"] else 0.0
            except ValueError:
                table[key] = 0.0
    return table

def haversine_km(lon1, lat1, lon2, lat2):
    r = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*r*math.asin(min(1.0, math.sqrt(a)))

def read_rt1(zpath, state, county):
    """yield (cfcc, tract_key, bg, length_km)"""
    with zipfile.ZipFile(zpath) as z:
        name = [n for n in z.namelist() if n.upper().endswith(".F51")][0]
        data = z.read(name).decode("latin-1")
    for line in data.split("\n"):
        if len(line) < 210 or line[0] != "1":
            continue
        cfcc = line[55:58]
        ctnl = line[170:176]
        blkl = line[182:186]
        try:
            flon = int(line[190:200]) / 1e6; flat = int(line[200:209]) / 1e6
            tlon = int(line[209:219]) / 1e6; tlat = int(line[219:228]) / 1e6
            if flon == 0 or tlon == 0:
                continue
        except ValueError:
            continue
        basic, suf = ctnl[0:4].strip(), ctnl[4:6].strip()
        tract = basic + suf
        bg = blkl[0:1]
        yield cfcc, tract, bg, haversine_km(flon, flat, tlon, tlat)

def cfcc_group(c):
    if c.startswith("A1"): return "A1_limited_access"
    if c.startswith("A2"): return "A2_primary"
    if c.startswith("A3"): return "A3_secondary"
    if c.startswith("A4"): return "A4_local"
    if c.startswith("A5") or c.startswith("A6") or c.startswith("A7"): return "A5-A7_other"
    return None

def density_bin(d):
    if d >= 2000: return ">=2000"
    if d >= 500: return "500-2000"
    if d >= 150: return "150-500"
    if d >= 50: return "50-150"
    return "<50"

# proposed policy (provenance.md section 4.2)
def keep(grp, dens, has_data):
    if grp in ("A1_limited_access", "A2_primary"): return True
    if grp == "A3_secondary": return dens >= 150
    if grp == "A4_local":
        if dens >= 2000: return True     # simulated "keep all" upper bound; doc says 40-60% sample
        if dens >= 500: return True      # simulated "keep all" upper bound; doc says 20-30% sample
        if dens >= 150: return False     # only if connects to kept A3+ (graph rule, not simulated)
        if dens >= 50: return False
        return False
    return False

def main():
    bg = load_bg_density()
    print(f"block-group density rows: {len(bg)}")
    out_rows = []
    summary = []
    for (state, county), zpath in COUNTIES.items():
        stats = {}
        total_km = 0.0
        kept_km = 0.0
        keep_all_a4_dense = 0.0
        n = 0
        matched = 0
        for cfcc, tract, bgd, km in read_rt1(zpath, state, county):
            grp = cfcc_group(cfcc)
            n += 1
            if grp is None:
                continue
            d = bg.get((state, county, tract, bgd))
            has = d is not None
            if has: matched += 1
            d = d or 0.0
            total_km += km
            key = (grp, density_bin(d))
            st = stats.setdefault(key, [0.0, 0])
            st[0] += km; st[1] += 1
            if keep(grp, d, has):
                kept_km += km
                if grp == "A4_local":
                    keep_all_a4_dense += km
        # A3 kept share is 100% by density>=150 rule; report
        print(f"{COUNTY_NAMES[(state,county)]:<18} RT1 chains={n:>6} joined-to-BG-density={matched:>6} total_km={total_km:>9.1f} "
              f"kept(a1/a2 all + a3 dens>=150 + a4 dens>=500 all)={kept_km:>9.1f} ({100*kept_km/total_km if total_km else 0:.1f}%)")
        summary.append((COUNTY_NAMES[(state,county)], n, matched, total_km, kept_km))
        for (grp, b), (kms, cnt) in sorted(stats.items()):
            out_rows.append(dict(county=COUNTY_NAMES[(state,county)], state_fips=state, county_fips=county,
                                 cfcc_group=grp, density_bin=b, chains=cnt, road_km=round(kms, 3),
                                 pct_of_county_road_km=round(100*kms/total_km, 2) if total_km else 0))
    with open(os.path.join(OUT, "road_length_by_cfcc_density_1992tiger.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["county","state_fips","county_fips","cfcc_group","density_bin","chains","road_km","pct_of_county_road_km"])
        w.writeheader(); w.writerows(out_rows)
    print(f"\nwrote {len(out_rows)} rows -> derived/road_length_by_cfcc_density_1992tiger.csv")
    print("\nCalibration summary (TIGER-1992 road km by CFCC group / 1990 BG density bin):")
    for r in out_rows:
        if r["county"] in ("San Francisco CA","Clark NV"):
            print(f"  {r['county']:<18} {r['cfcc_group']:<18} dens {r['density_bin']:<9} km={r['road_km']:>9.1f} ({r['pct_of_county_road_km']:>5.1f}%)")

if __name__ == "__main__":
    main()

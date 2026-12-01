#!/usr/bin/env python3
"""
simulate_sparsification_policy.py -- Turn the TIGER-1992 x 1990-density calibration
(road_length_by_cfcc_density_1992tiger.csv) into expected kept-road-length fractions
for the two candidate sparsification policies in research/historical/provenance.md §4.

Reads:  data/raw/historical/derived/road_length_by_cfcc_density_1992tiger.csv
Writes: data/raw/historical/derived/sparsification_policy_simulation_1992tiger.csv
        + prints a per-county table of kept length and kept share.
"""
import csv, os

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OUT = os.path.join(BASE, "data", "raw", "historical", "derived")

# keep-fraction by (cfcc_group, density_bin). A1/A2 = 1.0 (always kept).
# "moderate" = target mid-density compression; "aggressive" = game-style thinning.
POLICIES = {
    "moderate": {
        ("A1_limited_access",): 1.0, ("A2_primary",): 1.0,
        "A3_secondary": {"150-500":1.0, "500-2000":1.0, ">=2000":1.0, "50-150":0.0, "<50":0.0},
        "A4_local": {">=2000":0.40, "500-2000":0.20, "150-500":0.08, "50-150":0.0, "<50":0.0},
        "A5-A7_other": {">=2000":0.10, "500-2000":0.10, "150-500":0.0, "50-150":0.0, "<50":0.0},
    },
    "aggressive": {
        ("A1_limited_access",): 1.0, ("A2_primary",): 1.0,
        "A3_secondary": {"150-500":1.0, "500-2000":1.0, ">=2000":1.0, "50-150":0.0, "<50":0.0},
        "A4_local": {">=2000":0.20, "500-2000":0.08, "150-500":0.0, "50-150":0.0, "<50":0.0},
        "A5-A7_other": {">=2000":0.0, "500-2000":0.0, "150-500":0.0, "50-150":0.0, "<50":0.0},
    },
}

def frac(policy, group, bin_):
    p = policy
    if (group,) in p:
        return p[(group,)]
    return p.get(group, {}).get(bin_, 0.0)

def main():
    rows = list(csv.DictReader(open(os.path.join(OUT, "road_length_by_cfcc_density_1992tiger.csv"), newline="", encoding="utf-8")))
    counties = sorted({r["county"] for r in rows})
    out = []
    print(f"{'county':<18} {'total_km':>9} {'moderate_km':>11} {'moderate_%':>10} {'aggressive_km':>13} {'aggressive_%':>12}")
    for c in counties:
        tot = sum(float(r["road_km"]) for r in rows if r["county"] == c)
        res = {}
        for pname, pol in POLICIES.items():
            kept = sum(float(r["road_km"]) * frac(pol, r["cfcc_group"], r["density_bin"])
                       for r in rows if r["county"] == c)
            res[pname] = (kept, 100*kept/tot if tot else 0)
        print(f"{c:<18} {tot:>9.1f} {res['moderate'][0]:>11.1f} {res['moderate'][1]:>9.1f}% {res['aggressive'][0]:>13.1f} {res['aggressive'][1]:>11.1f}%")
        for pname in POLICIES:
            out.append(dict(county=c, policy=pname, total_road_km=round(tot,3),
                            kept_road_km=round(res[pname][0],3), kept_pct=round(res[pname][1],2)))
    # per-class kept shares under moderate policy (for the doc)
    with open(os.path.join(OUT, "sparsification_policy_simulation_1992tiger.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["county","policy","total_road_km","kept_road_km","kept_pct"])
        w.writeheader(); w.writerows(out)
    print("\nwrote derived/sparsification_policy_simulation_1992tiger.csv")

if __name__ == "__main__":
    main()

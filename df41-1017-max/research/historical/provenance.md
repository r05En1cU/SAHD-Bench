# 1990 Census density + 1992 Caltrans map — provenance, data dictionary and sparsification method

**Task:** shared task `task-3` (GTA San Andreas HD map redesign — historical-data archivist)
**Prepared by:** `archivist`
**Retrieval date (all downloads):** **2026-12-01 UTC**
**Write scope:** `research/historical/` and `data/raw/historical/` only.

---

## 0. TL;DR for the map builder (read this first)

| Need | Status | Where |
|---|---|---|
| 1990 population/density at **census tract** level | **OBTAINED — real 100 % census counts, not a proxy** | `data/raw/historical/derived/studyarea_1990_tract_density.csv` (3,484 tracts, 9 counties) |
| 1990 population/density at **block-group** level | **OBTAINED** | `data/raw/historical/derived/studyarea_1990_blockgroup_density.csv` (12,107 BGs) |
| Ready-to-load density points (lon/lat + density) | **OBTAINED** | `…/studyarea_1990_tract_density_points.geojson`, `…/studyarea_1990_blockgroup_density_points.geojson` |
| 1990 **urbanized-area boundary polygons** | **OBTAINED** (396 UAs nationally, 40 in CA/NV; SF–Oakland 7360, San Jose 7400, Los Angeles 4480, Las Vegas 4120) | `…/derived/urbanized_areas_1990_national.geojson`, `…/urbanized_areas_1990_CA_NV.geojson` |
| 1992 Caltrans State Highway Map scan | **NOT AVAILABLE ONLINE** — no 1992 edition located (§3). Nearest official: **1990** Caltrans *State Highway Map*, high-res scan downloaded (9,113 × 16,148 px) | `data/raw/historical/caltrans_map_1990/` |
| Official 1992 state highway route list with classifications | **NOT AVAILABLE ONLINE** (Caltrans archive: electronic HPMS data only back to 1996; earlier only hard copy). Substitutes in §3.4 | — |
| Method to sparsify TIGER 1992 roads by 1990 density | **Documented** with concrete thresholds, join keys, fallback | §4 |

**Key advantage:** 1992 TIGER/Line Record Type 1 carries the *1990 census tract/BNA code and block number for each side of every road chain* (bytes 171–190, §4.1). The density join is therefore **exact and attribute-based — no geocoding or spatial join needed**.

---

## 1. Primary source obtained: 1990 Census STF1A (Summary Tape File 1A), 100 % counts

### 1.1 What we got and from where

The Census Bureau still serves the **1990 Census CD-ROM disc images and dBASE extract files** at `https://www2.census.gov/census_1990/`.

| File (saved under `data/raw/historical/`) | Bytes | Source URL | Notes / checksum |
|---|---|---|---|
| `CD90_1A_9_2/all.zip` | 77,601,338 | `https://www2.census.gov/census_1990/CD90_1A_9_2/all.zip` | 1990 STF1A CD-ROM, *Pacific Division Vol. 2 — California* (whole disc: 10 dBASE segments + readme + reference DBFs). sha256 `86fbd301…30de40b` |
| `CD90_1A_9_2/stf1a0ca.dbf` | 54,887,341 | extracted from above (segment 0) | CA identification fields + tables P1–P10; **this is the file used for extraction**. sha256 `241abd77…97d029` |
| `CD90_1A_8/stf1a0nv.dbf` | 2,526,461 | `https://www2.census.gov/census_1990/CD90_1A_8/stf1a0nv.dbf` | Nevada segment 0 (*Mountain Division* disc). sha256 `4701178e…42370b` |
| `CD90_1A_8/stf1stru.dbf` | 5,420 | `…/CD90_1A_8/stf1stru.dbf` | field dictionary for the 67 identification fields |
| `CD90_1A_8/tables.dbf` | 123,012 | `…/CD90_1A_8/tables.dbf` | table/cell dictionary (1350 rows) |
| `CD90_1A_8/cnamesnv.dbf` | 1,372 | `…/CD90_1A_8/cnamesnv.dbf` | county names/FIPS for NV |
| `CD90_1A_9_2/document/*.asc` (22 files) | 553,000 total | `https://www2.census.gov/census_1990/CD90_1A_9_2/document/` | official ASCII technical documentation (`iden_ftn.asc`, `sum_lev.asc`, `howtouse.asc`, `append_a..j.asc`) |
| `90STF1A-CA.ZIP` | 80,216,812 | `https://www2.census.gov/census_1990/STF1A_ASCII/90STF1A-CA.ZIP` | *belt-and-braces*: official fixed-width ASCII version of the same STF1A data (kept for verification/alternative parsing; not used — dBASE is far easier). sha256 `df75fe9f…edf1a78` |
| `90STF1A-NV.ZIP` | 3,252,460 | `…/STF1A_ASCII/90STF1A-NV.ZIP` | same, Nevada. sha256 `0c7907cd…c3f12` |

A complete inventory with **size + SHA-256 for all 69 downloaded/derived files** is in `data/raw/historical/MANIFEST.csv`.

### 1.2 Licensing / rights

* **U.S. Census Bureau data (STF1A dBASE, documentation, ASCII files, TIGER/Line):** U.S. Government work — **public domain** in the U.S. (17 U.S.C. §105); no copyright, no registration, no click-through. The Census Bureau asks for source citation but places no redistribution restriction. Safe to ship derived tables in the game pipeline (with attribution).
* **David Rumsey Map Collection images (1990 Caltrans map scans, §3.3):** **CC BY-NC-SA 3.0**, credit line required: *"David Rumsey Map Collection, David Rumsey Map Center, Stanford Libraries."* → **non-commercial / share-alike**; use for *internal validation only*, do **not** ship the raster in the game package. (Rights text taken verbatim from the Internet Archive item metadata of both items.)
* **Caltrans ArcGIS services (§3.4):** State of California public data; Caltrans terms of use apply (attribution). Used only as a live validation reference.

### 1.3 Why this is authoritative (validation performed)

* CA state total recovered from STF1A = **29,760,021** (official 1990 census count: 29,760,021 — match)
* NV state total = **1,201,833** (1990 NV = 1,201,833 — match)
* `sum(all 5,858 CA tract populations) == 29,760,021` → **delta +0**; `sum(21,519 CA block groups)` → **delta +0**
* NV: `sum(269 tracts) = sum(841 BGs) = 1,201,833` → **delta +0**
* Spot checks against published 1990 county counts: Los Angeles 8,863,164; Orange 2,410,556; Santa Clara 1,497,577; Alameda 1,279,182; Contra Costa 803,732; San Francisco 723,959; San Mateo 649,623; Marin 230,096; Clark NV 741,459 — all match published 1990 values.
* Land areas match official values: San Francisco County `AREALAND = 120,955` thousandths km² = **120.96 km²** (official ≈ 121 km²) → density 5,985 /km² (published ≈ 6,000 /km²).
* Top-density block groups are the expected extreme outliers (San Quentin prison; downtown SF ≈ 37,000–54,700 /km²) — a sanity signature of real 1990 data.

### 1.4 Study-area coverage (9 target counties)

| state-county | name | 1990 pop | land km² | density /km² | tracts |
|---|---|---|---|---|---|
| CA-037 | Los Angeles | 8,863,164 | 10,515.3 | 842.9 | 1,652 |
| CA-059 | Orange | 2,410,556 | 2,045.3 | 1,178.6 | 484 |
| CA-085 | Santa Clara | 1,497,577 | 3,344.3 | 447.8 | 385 |
| CA-001 | Alameda | 1,279,182 | 1,910.1 | 669.7 | 314 |
| CA-013 | Contra Costa | 803,732 | 1,865.5 | 430.8 | 168 |
| NV-003 | Clark | 741,459 | 20,488.7 | 36.2 | 120 |
| CA-075 | San Francisco | 723,959 | 121.0 | 5,985.4 | 152 |
| CA-081 | San Mateo | 649,623 | 1,163.2 | 558.5 | 158 |
| CA-041 | Marin | 230,096 | 1,346.2 | 170.9 | 51 |
| **TOTAL** | | **17,199,348** | | | **3,484** |

(block groups in the same 9 counties: **12,107**)

### 1.5 Field definitions used (from the official `document/iden_ftn.asc` footnotes)

| Field | Meaning | Encoding |
|---|---|---|
| `SUMLEV` | summary level | `040` state, `050` county, `060` county subdivision, `070/080` place/remainder, `140` census tract / BNA, `150` block group, `155/160` place, `091` full-hierarchy block group, `210–221` AI/AN areas, `500` congressional district |
| `CNTY` | county FIPS (3) | e.g. `037` = Los Angeles |
| `TRACTBNA` | census tract or BNA (6) | 4-digit basic number + 2-digit suffix (0000–9499 tracts, 9500–9989 BNAs) |
| `BLCKGR` | block group (1) | only on SUMLEV 150 records; TIGER has no BG field — BG = first digit of block number |
| `POP100` | **total persons, 100 % count** (footnote 18) | integer |
| `P0010001` | Persons (table P1, cell 1) | equals POP100 at every level checked |
| `HU100` | housing units (100 %) | integer |
| `AREALAND` | **land area in thousandths (0.001) of a square kilometre** (footnote 12) | implied decimal; km² = value / 1000 |
| `AREAWAT` | water area, same units (footnote 13) | implied decimal |
| `INTPTLAT` / `INTPTLNG` | internal point (centroid-like point guaranteed inside polygon), **degrees with implied 6 decimals and leading hemisphere sign** (footnote 16/17) | `+37808350` → 37.808350; `-122410370` → −122.410370 |

---

## 2. Derived data (ready to use)

Directory: `data/raw/historical/derived/` — produced by `research/historical/scripts/extract_1990_stf1a.py`
(stdlib-only Python; re-runnable: `python research/historical/scripts/extract_1990_stf1a.py`).

**Common columns** (`BASE_COLS`):
`state_fips, state, county_fips, county_name, tract, block_group, name, pop_1990, hu_1990, land_sqkm, water_sqkm, density_per_sqkm, density_per_sqmi, lat, lon`

| File | Rows | Content |
|---|---|---|
| `studyarea_1990_tract_density.csv` | 3,484 | **study area (9 counties) tracts** — primary density table |
| `studyarea_1990_blockgroup_density.csv` | 12,107 | study area block groups — finest resolution |
| `studyarea_1990_tract_density_points.geojson` | 3,484 | tract internal points as WGS84 Point features with `pop_1990, land_sqkm, density_per_sqkm` |
| `studyarea_1990_blockgroup_density_points.geojson` | 12,107 | same at block-group level |
| `census1990_stf1a_CA_tracts.csv` | 5,858 | **all** CA tracts/BNAs |
| `census1990_stf1a_CA_blockgroups.csv` | 21,519 | all CA block groups |
| `census1990_stf1a_CA_tract_density_points.geojson` / `…_blockgroup_density_points.geojson` | 5,858 / 21,519 | CA-wide points |
| `census1990_stf1a_NV_tracts.csv` / `…_NV_blockgroups.csv` | 269 / 841 | all NV tracts / BGs |
| `census1990_stf1a_NV_tract_density_points.geojson` / `…_blockgroup_density_points.geojson` | 269 / 841 | NV points |
| `census1990_stf1a_places_CA_NV.csv` | 932 | incorporated places + CDPs with pop, land area, density, internal point — **fallback proxy source** (§4.4) |
| `census1990_stf1a_counties_CA_NV.csv` | 75 | all CA+NV counties, pop/land/density/point |
| `urbanized_areas_1990_national.geojson` | 396 | 1990 UA polygons (WGS84; `UA` = 4-digit 1990 UA code, `NAME`, `PARTS`, `approx_area_km2`) |
| `urbanized_areas_1990_CA_NV.geojson` | 40 | CA/NV subset (includes SF–Oakland `7360`, San Jose `7400`, Los Angeles `4480`, Oxnard–Ventura `6000`, Riverside–San Bernardino `6780`, Las Vegas `4120`) |
| `urbanized_areas_1990_CA_NV.csv` | 40 | UA code/name/parts/bbox/area summary (useful for choosing masks) |
| `road_length_by_cfcc_density_1992tiger.csv` | 94 | **calibration**: TIGER-1992 road km per county × CFCC group × 1990 BG density bin (for 4 sampled counties) |
| `sparsification_policy_simulation_1992tiger.csv` | 8 | expected kept-road km / % for the "moderate" and "aggressive" policies, per sampled county |

Notes for loading:
* `lat/lon` are decimal degrees (WGS84/NAD83-consistent); `density_per_sqkm` is `pop_1990 / land_sqkm`, empty when `land_sqkm == 0` (water-only areas).
* `tract` values are zero-padded 6-char concatenations of 4-digit basic number + 2-digit suffix exactly as in the STF1A `TRACTBNA` field (`"0101"` = tract 101, `"122098"` = tract 1220.98).
* The tract/BG **internal points** are guaranteed inside the polygon and are good enough to rasterize a density surface without any geometry; for exact area-weighted rasterization, join to TIGER 1992 polygon/RT-I records instead (§4.1).

---

## 3. Caltrans 1992 State Highway Map — search result and what to use instead

### 3.1 What was asked
A **1992** (or nearest 1991/1993) Caltrans California State Highway Map scan/PDF, or the official 1992 state highway route list with route classifications.

### 3.2 Finding: **no 1992 Caltrans statewide map exists in any accessible digital collection**

Searched and verified: Caltrans website (current + Wayback archived pages via the CDX API), Internet Archive full-text/advanced search, David Rumsey Map Collection (LUNA JSON API), Library of Congress (search API blocked by Cloudflare; item-level API checked), and map-collector/bibliographic catalogues (J.C. Smith "California Official Maps", California Highways, SoCalGIS). Results:

* **David Rumsey Map Collection** (the main digitised source of Caltrans maps) holds Caltrans *State Highway Map* editions: **1960–1970, 1977, 1981, 1986, 1988, 1990, 2005**. Query `https://www.davidrumsey.com/luna/servlet/as/search?q=state+highway+map&os=0&bs=200&output=json` → 1990 is the **latest 20th-century edition digitised** (List No `6354.002` front / `6354.003` verso).
* **J.C. Smith, "California Official Maps" catalogue** (`https://jmichaelsmith.net/california-official-maps/`), a detailed bibliographic list of every known Caltrans and Division of Tourism state-map edition: Caltrans editions run **… 1988, 1990, 1994, 2000, 2003, 2005, 2009 …** — **there is no 1992 Caltrans edition** (a 1994 edition exists; the catalogue notes these maps are "exceptionally hard to find" because they were printed for reports, not motorists). The California **Division of Tourism** official state maps do include 1991 and 1993 editions, but those are tourism maps, not Caltrans classification maps.
* **Caltrans's own historical-map digitisation** (SoCalGIS post re: "California State Highway System 1918–1990" atlas, `https://socalgis.org/2015/02/04/california-state-highway-system-1918-1990/`) is the Rumsey 1990-and-earlier set — again stopping at 1990.
* **No 1994 scan located** either (not in Rumsey/IA/LOC); item `dr_state-highway-map-1990-6354002` is the nearest official statewide map available as a file.

### 3.3 Nearest official artefact actually downloaded — **Caltrans State Highway Map, 1990**

Saved in `data/raw/historical/caltrans_map_1990/`:

| File | Pixels / bytes | Source |
|---|---|---|
| `caltrans_state_highway_map_1990_6354002_fullres.jpg` | 9,113 × 16,148 / 6,242,523 B | `https://www.davidrumsey.com/luna/servlet/iiif/RUMSEY~8~1~239483~5511824/full/9113,/0/default.jpg` (IIIF service of David Rumsey item **6354.002**, "State Highway Map, 1990") |
| `caltrans_state_highway_map_1990_6354002_halfres.jpg` | 4,557 × 8,074 / 2,277,237 B | `…/full/4557,/0/default.jpg` |
| `caltrans_state_highway_map_1990_verso_6354003_iiif2400.jpg` | 2,400 × 4,260 / 1,046,920 B | `https://www.davidrumsey.com/luna/servlet/iiif/RUMSEY~8~1~239487~5511825/full/2400,/0/default.jpg` (item **6354.003**, verso) |
| `…_6354002_Size4.jpg` / `…_6354003_Size4.jpg` | 867 × 1,536 / 417,611 + 448,136 B | low-res web derivatives from `https://archive.org/download/dr_state-highway-map-1990-6354002/6354002.jpg` and `…/dr_verso-state-highway-map-1990-6354003/6354003.jpg` |

**Metro-area crops for label/class reading** (native resolution, 1990 map): `caltrans_map_1990/crops/caltrans_1990map_bay_area_native_2000x1450.jpg` (SF–Oakland–San Jose–Vallejo) and `caltrans_map_1990/crops/caltrans_1990map_la_basin_native_2000x1700.jpg` (Malibu/Santa Monica/LA/Long Beach/Orange County edge). Las Vegas is **not** on this map — it is a California-only map (Nevada appears only as a blank/border margin), so Clark County validation must rely on TIGER CFCC + (optionally) NDOT/the 2000 UA TIGER data, not on the Caltrans sheet. `_inspect_legend.jpg` and `_inspect_grid_overview.jpg` are working references that locate the metro areas on the sheet.

Title block reads: **"STATE HIGHWAY MAP / STATE OF CALIFORNIA / DEPARTMENT OF TRANSPORTATION"**. The legend (verified in the crop `_inspect_legend.jpg`) symbolises:
**Freeways** (full access control), **Expressways** (limited access control), **Conventional** (no access control), **Under Construction**, unconstructed/planning routes, **4 or more lanes**, **2 lanes**; route shields for **Interstate Highway**, **U.S. Highway**, **California State Sign Route**, **California State Legislative Route**; plus interchange/toll symbols, and **Urbanized Area** shading.
Rights: CC BY-NC-SA 3.0, credit "David Rumsey Map Collection, David Rumsey Map Center, Stanford Libraries" — **internal validation only**.

**Caveat:** 1990 ≠ 1992. Known 1990→1993 changes relevant here: I-105 / Route 105 (LA) opened 1993 (shown under construction on the 1990 map); Route 480 Embarcadero Freeway closed 1991; various expressway upgrades. For a *game* sparsification pass these differences are immaterial, but do not treat the 1990 map as a precise 1992 factual authority.

### 3.4 What can still be used to validate TIGER 1992 road classes (in order of authority)

1. **TIGER/Line 1992's own CFCC codes** — the road class is *already in* the data being sparsified. TIGER docs: "the most frequent CFCC for a state highway is A21, but complete chains marking State Highway 32 may have CFCC A01, A40, or A21" (`https://www2.census.gov/geo/tiger/TIGER1992/Documentation/CHAPTER3.txt`). So: **A1x = limited-access (Interstate/other), A2x = primary highway without limited access, A3x = secondary/connecting, A4x = local/neighborhood/rural, A5x–A7x = trails/other**; F/R/S codes are non-road features. Do not trust CFCC alone for "is this a state route" — see #2/#3.
2. **1990 Caltrans map (§3.3)** — overlay the kept/thinned network; verify that all red "Freeway" and green "Expressway" alignments remain in the thin network and that state-route shields are preserved. At full resolution the Bay Area / LA / Las Vegas areas are readable; larger road classes and shields are unambiguous.
3. **Caltrans official current classification web services** (live ArcGIS REST, authoritative modern analogue — *not 1992*):
   * **CRS Functional Classification** (the official California Road System functional-class network; fields `EventID, RouteID, F_System, County_label, Caltrans_District`):
     `https://caltrans-gis.dot.ca.gov/arcgis/rest/services/CHhighway/CRS_Functional_Classification/FeatureServer/0`
     (supports `f=geojson`, `where=County_label='Los Angeles'`, pagination `resultOffset`; max 2,000 records/page; verified reachable 2026-12-01.)
   * **SHN Postmiles / SHN Odometer / State Highway System Intersection / All_Roads / National_Highway_System**:
     `https://caltrans-gis.dot.ca.gov/arcgis/rest/services/CHhighway/SHN_Postmiles/FeatureServer`,
     `…/CHhighway/SHN_Odometer/…`, `…/CHhighway/All_Roads/…`, `…/CHhighway/National_Highway_System/…`
     (folder listing: `https://caltrans-gis.dot.ca.gov/arcgis/rest/services/CHhighway?f=json`).
   * Caveat: current network, ~34 years newer; use as *corroboration* for route identity/class, not as a 1992 snapshot.
4. **Caltrans's own statement that no 1992 electronic route data is public.** Archived Caltrans HPMS Data Library page (Wayback snapshot 2008-08-29): *"The maintained mileage and DVMT for each jurisdiction in California is available electronically as far back as 1996. Reports from years prior to that may be found in the Assembly of Statistical Reports (ASR) … available in hard copy as far back as 1978."*
   URL: `http://web.archive.org/web/20080829153126/http://dot.ca.gov/hq/tsip/hpms/hpmsarchives.php`
   → An official **1992 route list with classifications exists only as paper** (Caltrans "Assembly of Statistical Reports 1992" / "1992 Traffic Volumes on California State Highways"); not online as of 2026-12-01.
5. **Statutory route list** (route *definitions*, not classes): California Streets & Highways Code sections 300-635, official at `https://leginfo.legislature.ca.gov/` (current code; 1992 definitions changed little for the routes in question). Secondary (unofficial) cross-reference: `https://en.wikipedia.org/wiki/List_of_state_highways_in_California`.

**Conclusion for §3:** build the density sparsification with TIGER-1992 CFCC as the class backbone, validate visually against the downloaded 1990 Caltrans map, and use Caltrans CRS Functional Classification only to resolve doubtful route identities. Record in the final map manifest that the class-validation reference is **1990-dated**.

---

## 4. Concrete method: density-weighted sparsification of TIGER/Line 1992 roads

### 4.1 Join keys (exact, attribute-based)

TIGER/Line 1992 **Record Type 1** (one per complete chain / `TLID`) contains the 1990 census tract/BNA and block number for the **left and right side** of every chain. Field layout from the official 1992 documentation (`https://www2.census.gov/geo/tiger/TIGER1992/Documentation/CHAPTER6.txt`, Record Type 1 layout):

| Bytes | Field | Meaning |
|---|---|---|
| 171–174 | `CTBNAL` basic number | 1990 tract/BNA, left side |
| 175–176 | `CTBNAL` suffix | |
| 177–180 | `CTBNAR` basic number | 1990 tract/BNA, right side |
| 181–182 | `CTBNAR` suffix | |
| 183–186 | `BLKL` | 1990 block number, left (first digit = **BG**) |
| 187–190 | `BLKR` | 1990 block number, right (first digit = **BG**) |
| (elsewhere in RT1) | `CFCC` | feature class (road class) |
| (elsewhere in RT1) | `FEDIRP/FENAME/FETYPE/FEDIRS` | primary name (route names like "State Hwy 99") |
| RT4/RT5 | `FEAT` | alternate feature IDs (route numbers as alternate names) |
| RT2 | `LONG1..10 / LAT1..10` | shape points, implied 6 decimals |

Join pseudo-code (both sides; TIGER blank = outside county/water → density 0):

```
density[(state, county, tract6, bg1)]  # from studyarea_1990_blockgroup_density.csv
pop, land  = lookup(county, tract, int(block[0]))     # block-group row
densL = pop / land  if land > 0 else 0
densR = ... same for right side ...
chain.density = 0.5 * (densL + densR)   # boundary roads: mean of both sides
chain.urban   = inside 1990 UA polygon (spatial flag, optional)
```

**Verified against the map builder's actual TIGER 1992 files** (`data/raw/tiger1992/06075/TGR06075.F51`, 16,882 Record Type 1 chains for San Francisco): CFCC sits at bytes 56–58 (`A01, A11, A15, A21, A31, A35, A40, A41, A63, …`), `CTBNAL`/`CTBNAR` at 171–182 (e.g. `0601  `/`0601  `), `BLKL`/`BLKR` at 183–190 (e.g. `103B`). CFCC distribution in SF: `A40` 11,831; `A35` 1,280; `A31` 1,132; `A41` 385; `A11` 309; `A21` 211; `A15` 48; `A01` 87 — so the real data is exactly as documented and the join keys are present.

If a county's area is BNAs instead of tracts, the same key works (STF1A `TRACTBNA` covers both). For 1992-vs-1990 tract suffix revisions (.70–.98, TIGER docs Ch. 4) the STF1A suffix is already present, so the join is direct. For SUMLEV 150 block groups, the `BLCKGR` field gives the digit directly.

### 4.2 Class policy (CFCC → keep/drop)

Deterministic tiering first, scoring second:

| Tier | CFCC | Action |
|---|---|---|
| 1 | `A1*` (limited access: Interstate/other freeway) | **always keep** (100 %) |
| 2 | `A2*` (primary highway without limited access) | **always keep** (100 %) |
| 3 | `A3*` (secondary/connecting) | keep if `max(densL,densR) >= 150 /km²` **or** chain intersects a 1990 UA polygon; then re-add chains needed for graph connectivity |
| 4 | `A4*` (local/neighborhood/rural) | density-tiered subsample (below) |
| 5 | `A5*, A6*, A7*` (trail / special / other route) | keep only when they connect two kept chains (bridge/tunnel continuity) or lie inside the densest 10 % of the study area |
| — | `F*, R*, S*` (boundaries, hydrography, rails) | not roads — exclude from the road layer |

**A4 (local) density tiers** for the 9-county study area (densities from the real 1990 data; tune per game budget):

| chain density (pop/km²) | suggested retention | rationale |
|---|---|---|
| >= 2,000 | keep ~40–60 % (prefer through-streets: longer chains, higher node degree) | dense urban grid; GTA:SA-style maps compress grids but must feel dense |
| 500–2,000 | keep ~20–30 % | inner suburbs |
| 150–500 | keep ~10 % only if it connects to a kept A3+ chain, else drop | outer suburbs / exurbs |
| 50–150 | keep only chains adjacent to the 1990 UA boundary or a place with >= 2,500 pop | rural fringe |
| < 50 | drop (keep A1/A2/A3 only) | open desert/agriculture — the Las Vegas Valley outside the UA, most of Clark County |

Tie-break inside a tier: sort by `(class_rank, density, -chain_length, TLID)` and take the first N %; if stochastic sampling is preferred, seed the RNG with the county FIPS for reproducibility. **Connectivity post-pass:** repeatedly remove dangling 1-degree nodes with chain length < 200 m, then re-add the shortest dropped A3/A4 chain that reconnects an isolated kept component >= 1 km from the main component (keeps the road graph traversable for the game).

Blue-noise / per-cell alternative (better visual uniformity): bucket the study area into ~1 km hexes or 0.01° grid cells; each cell's target kept road length is a monotone function of its 1990 density (e.g. `L_target = clamp(0.6 + 4.0 * log10(dens+1), 0.5, 9) km per km²`), then choose chains per cell until the target is met with tier-1/2 always included first.

### 4.3 Validation checks (do these before shipping)

1. `len(kept CFCC A1/A2) / len(all A1/A2)` = 1.00 in the 9 counties.
2. Every route shield visible on the 1990 Caltrans map in the three metro areas must have at least a contiguous kept polyline (overlay, or compare shield bounding boxes against kept-chain geometry).
3. County-level kept-road-length fractions — **calibrated on the actual TIGER-1992 network and 1990 BG densities** (§4.6): with the "moderate" policy expect San Francisco ≈ 45 %, Los Angeles ≈ 33 %, Alameda ≈ 29 %, Clark NV ≈ 18 % of total centerline km; with the "aggressive" policy ≈ 31 %, 19 %, 16 %, 14 %. (Clark's floor is set by the always-kept A1/A2 desert highway mileage.) Re-run `scripts/simulate_sparsification_policy.py` after changing keep-fractions to see the effect on all 9 counties once the other 5 are calibrated.
4. Density-weighted length profile: median kept-chain density should be >= 5× the median of dropped chains.
5. Sanity: no kept A4 chain with density > 2,000 /km² located more than 2 km outside a 1990 UA polygon.

### 4.4 Fallback if tract/block-group data were unavailable (documented for completeness)

This is **not** the situation (real tract/BG data was obtained), but the required fallback is:

1. Use `census1990_stf1a_places_CA_NV.csv` — **932 incorporated places and CDPs** with 1990 **population**, **land area (km²)** and **internal point (lon/lat)**, i.e. one defensible density point per settlement (density = pop / land_km²). Include 1990 county totals (`census1990_stf1a_counties_CA_NV.csv`) to distribute residual population outside places.
2. Rasterize a smooth density surface: `dens(x,y) = sum_i k_i * (pop_i / max(area_i,1)) * exp(-d_i^2 / (2*sigma^2))`, with `sigma ≈ 2.5 km` for urban places (pop >= 50,000) and `sigma ≈ 1.2 km` for small places; normalise per cell. Add a uniform background = (county pop − sum of place pops) / county land area.
3. Multiply by the **1990 UA mask** (`urbanized_areas_1990_*.geojson`) for the "urban" flag, and apply a distance-to-place-centroid decay for rural Clark County (drop nearly everything).
4. Apply the same CFCC tier table of §4.2 to the resulting surface. Expected accuracy loss: place-level granularity is coarse (one value per municipality; CDPs are statistical and often do not align with the built-up edge), so use only for coarse class-level sparsification, not for fine intra-urban weighting.

### 4.5 Scripts and reproduction

| Script | Purpose |
|---|---|
| `research/historical/scripts/extract_1990_stf1a.py` | parse the 1990 CD-ROM dBASE (CA segment 0 + NV segment 0) → §2 CSVs/GeoJSON; prints validation totals |
| `research/historical/scripts/ua1990_to_geojson.py` | parse `ua99_d90_shp.zip` → national/CA-NV UA GeoJSON + CSV |
| `research/historical/scripts/calibrate_road_density.py` | parse TIGER 1992 RT1 for 4 counties + 1990 BG density → `road_length_by_cfcc_density_1992tiger.csv` |
| `research/historical/scripts/simulate_sparsification_policy.py` | apply candidate keep-fractions to the calibration table → expected kept km/% per county |

Both are stdlib-only Python 3 and were executed successfully on 2026-12-01 (outputs = §2 table).

### 4.6 Calibration against the real TIGER-1992 network (executed 2026-12-01)

To turn the retention guesses into numbers, `scripts/calibrate_road_density.py` parsed the actual **TIGER/Line 1992 Record Type 1** files for 4 counties (SF 06075, Alameda 06001, Los Angeles 06037, Clark NV 32003), computed each chain's length from RT1 start/end nodes (bytes 191–228), looked up the 1990 block-group density by `CTBNAL` + first digit of `BLKL`, and tabulated km by CFCC group × density bin.
Result file: `derived/road_length_by_cfcc_density_1992tiger.csv` (94 rows); policy simulation: `derived/sparsification_policy_simulation_1992tiger.csv` (via `scripts/simulate_sparsification_policy.py`).

Totals parsed: San Francisco 16,882 chains / 1,685.5 km; Alameda 58,981 / 5,995.0 km; Los Angeles 287,534 / 32,190.1 km; Clark NV 63,021 / 11,830.9 km. **Join coverage** (chains with at least one side in the 1990 BG table): SF 15,423 (91 %), Alameda 43,542 (74 %), LA 224,516 (78 %), Clark 42,824 (68 %) — the remainder are chains with blank left/right tract codes (county-edge/water) or CFCC F/R/S non-road chains, exactly as the TIGER docs predict.

Distribution highlights that informed the tier thresholds:
* SF: 68 % of all road km is `A4` local street in tracts ≥ 2,000 /km²; `A3` = 13 % of km (state routes + secondary); `A1`+`A2` = only 4 % but must be kept. 
* Clark NV: **50 % of all road km is `A4` at < 50 /km²** (open desert grid) and a further 12 % of `A4` at 500–2,000 /km² — the density rule alone removes the Mojave fringe; the 216 km of `A1` and 749 km of `A2` at < 50 /km² (I-15/US-95 etc. through the desert) are kept by class, as intended.
* The always-kept classes are a small share of length in dense counties (SF 4 %, LA ~?) but dominate rural Clark County — so the policy naturally preserves the sparse intercity network.

Expected kept-road-length fractions from the policy simulation:

| county | total 1992 road km | "moderate" kept | "aggressive" kept |
|---|---|---|---|
| San Francisco CA | 1,685.5 | 767.6 (**45.5 %**) | 522.6 (**31.0 %**) |
| Los Angeles CA | 32,190.1 | 10,759.1 (**33.4 %**) | 6,072.5 (**18.9 %**) |
| Alameda CA | 5,995.0 | 1,719.3 (**28.7 %**) | 964.2 (**16.1 %**) |
| Clark NV | 11,830.9 | 2,117.0 (**17.9 %**) | 1,594.0 (**13.5 %**) |

If the game map needs lower road load, lower the `A4` keep-fractions (the dominant term in dense counties) before touching `A1`/`A2`/`A3`.

---

## 5. Sources consulted but not usable (status as of 2026-12-01 UTC)

| Source | HTTP status / behaviour | Why not used |
|---|---|---|
| NHGIS / IPUMS Data Finder (`https://data2.nhgis.org/`) | 200 (web app) | extraction requires a registered account; IPUMS extract API `https://api.ipums.org/extracts` → **403** without an API key; NHGIS has excellent 1990 STF tract data but is gated |
| ICPSR study pages (`https://www.icpsr.umich.edu/web/ICPSR/studies/9575`) | **403** | membership/login required |
| Census API (`https://api.census.gov/data/1990/…`) | redirect to `missing_key.html` | the API **does not serve 1990 decennial STF files** (decennial coverage starts 2000; `data.json` contains only 1990 CPS/Business Patterns, no STF) |
| MCDC / Missouri Census Data Center (`mcdc.missouri.edu`) | fetch failed (TLS/DNS unreachable from this environment) | historically hosted 1990 census extracts |
| UCLA / UC Berkeley library data archives | 404 / unreachable | subscription/login; no public bulk download |
| Library of Congress search API | 403 Cloudflare; item API reachable | LOC item 92686112 = **1992 AAA / Automobile Club of Southern California** map, not Caltrans, and not digitised (`digitized: false`) |
| David Rumsey / Internet Archive for a 1992/1994 Caltrans map | 200, item not present | see §3.2 |

**Outcome:** the authoritative data came from the Census Bureau's own 1990 CD-ROM mirrors (`www2.census.gov/census_1990/`) — public domain, no login, complete tract/BG detail. **No density proxying was necessary for Goal 1.**

---

## 6. Notes for the map builder / open questions

* **Clark County NV (Las Vegas Valley)** data is complete (120 tracts, 325 BGs, county pop 741,459) — but *all* of Clark County (20,489 km²) is included, so filter the density join by the **Las Vegas UA polygon** (`UA 4120`, 597.6 km² in 1990) for the "valley" subset.
* LA Basin was defined as **Los Angeles + Orange only** (per task). 1990 density data for Riverside/San Bernardino/Ventura is still present in `census1990_stf1a_CA_*.csv` if the map grows.
* 1990 census geography is stable across STF1A ↔ TIGER 1992 (TIGER is the source of that geography) — **no geocoding/spatial join is needed**, which is the main reason this method is fast and defensible.
* If a raster is wanted instead of points: storable as a single-band Float32 GeoTIFF (e.g. 100 m grid, study-area extent); tract/BG polygons are reproducible from TIGER 1992 RT-I/RT-A records + this CSV, so no extra download is needed.
* The 1990 UA GeoJSON's `MultiPolygon` elements may contain both outer rings and holes as separate polygon elements; render with even-odd/nonzero fill, or run a `make_valid`/polygonize step before area operations.
* **1990 UA codes are also inside the TIGER 1992 files the map builder already has:** Record Type A (`TGRssccc.F5A`) carries **`UA` = Census UA Code at bytes 81–84 and `URBFLAG` (urban/rural) at byte 85** (plus `CTBNA` 41–46 and `BLK` 47–50). Example from `TGR06075.F5A`: `…91111      7360U` → 1990 UA `7360` = San Francisco–Oakland, urban. So a **fully official in-data route** exists to 1990 UA polygon footprints: take RT-A polygons whose `UA` field matches the target UA code, and link them to chains through Record Type I (`CENIDL/POLYIDL`, `CENIDR/POLYIDR`). Use this to cross-check / replace the pre-built `urbanized_areas_1990_*.geojson` if desired — and note that polygons with blank `UA` are rural.
* **Canonical official 1990 UA product note:** the TIGER/Line 1992 documentation states the Census Bureau distributed a *TIGER/UA Limit File* containing "just the features that form the boundaries of the 1990 census urbanized areas (UA's) along with the codes" (offline order in 1993). The file used here (`PREVGENZ/ua/ua99_d90_shp.zip`) is the digitised equivalent; its **396 unique 4-digit UA codes match the 1990 UA universe exactly**, names are 1990-era ("Los Angeles, CA", not "Los Angeles--Long Beach--Santa Ana"), and the bounding boxes/areas are consistent with 1990 (SF–Oakland 2,666 km² with San Jose separate; LA 5,186 km²; Las Vegas 598 km²). An alternative derivation path if a dispute arises: Census 2000 UA TIGER/Line (`https://www2.census.gov/geo/tiger/tigerua/`) carries *both* 2000 UA and 1990 UA codes on its Record Type A (per its README), so 1990 UA boundaries can be rebuilt by dissolving Census-2000 blocks on their 1990-UA attribute.

---

## 7. Provenance checklist

* [x] Raw sources downloaded under `data/raw/historical/` (69 files, total ≈ 234 MB) with SHA-256 in `MANIFEST.csv`
* [x] Exact URLs recorded for every file (§1.1, §3.3, §5)
* [x] Retrieval date recorded: **2026-12-01 UTC**
* [x] Licensing recorded (§1.2)
* [x] Validation against official published 1990 totals with zero deltas (§1.3)
* [x] Caltrans 1992 search documented, nearest official source downloaded, validation workaround specified (§3)
* [x] 1990 urbanized-area boundaries obtained and converted (§2, §6)
* [x] Fallback proxy documented (§4.4)
* [x] Reproducible scripts under `research/historical/scripts/`
* [x] Thresholds calibrated against the real TIGER-1992 network and 1990 densities (§4.6)
* [x] Machine-readable inventory: `data/raw/historical/MANIFEST.csv`

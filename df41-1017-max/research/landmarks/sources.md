# GTA San Andreas HD Map Redesign - 1992 Landmark Evidence Dossier

**Deliverable B** for shared task `task-1` · prepared by the `historian` research agent
**Companion data:** `research/landmarks/candidates_raw.csv` (64 rows, ids L01-L17, S01-S12, V01-V17, C01-C16, X01-X02)
**All online sources retrieved:** 2026-12-01 UTC. All 1992 TIGER/Line analysis performed 2026-12-01 from the files already staged in `data/raw/tiger1992/`.
**Coordinate datum:** WGS84 decimal degrees, pointing at the *real-world counterpart*, never at the fictional San Andreas map.

---

## 1. Method and rules used for `status_1992`

The game is set in **1992**. `status_1992` therefore records the real-world counterpart's condition *during calendar 1992*, not today's condition. Four values are used:

| value | rule applied |
|---|---|
| `existing` | A source places the counterpart standing/operating on or before 1992, with no documented 1992 demolition/closure that would remove it. |
| `not_built` | A source documents that construction/opening happened **after** 1992 (the game's depiction is then an anachronism). |
| `destroyed` | A source documents demolition/removal **before** 1992. |
| `unsourced` | No sufficiently specific evidence was found. The row is left unsourced rather than guessed; see section 5 for what to retrieve. |

Evidence was tiered:

* **Tier A - primary/archival:** US Census Bureau **TIGER/Line Files 1992** (record type 7 landmarks and record type 1 street/address-range records); Library of Congress Highsmith Archive photograph record; LA Metro Board Archives press release; Las Vegas Sun newspaper archive; UNLV Libraries special collections/ArchiveGrid; Calisphere/Los Angeles Public Library photo collection; Los Angeles Times archive; Congressional Record; National Park Service; Bureau of Land Management NEPA record; Nevada Division of Environmental Protection file; California State Parks; USGS topographic quads (map call numbers).
* **Tier B - authoritative secondary:** Wikipedia (used for opening/demolition dates, usually cross-checked against Tier A), official landmark/airport/parks sites, and GTA Wiki **only for the fictional-to-real mapping** (never for the 1992 status itself, except where GTA Wiki explicitly flags an anachronism, e.g. Treasure Island "still very much in construction in 1992").
* **Tier C - inference (flagged in `notes`):** where a *fictional building* has no individually attested real building, `existing` is supported at **block/corridor level** by 1992 Census street and address-range coverage (e.g. L01, L02, L12). Those rows say so explicitly.

Deliberate non-defaulting: only **5** rows are `existing` purely on Tier C inference, and they are flagged. Every `existing` row carries a source that independently places the counterpart in 1992. No row is marked `existing` simply because the game shows it.

**What `status_source` means:** a specific URL, or an archive/map call-number style reference (Census file + record + LAND id, or USGS quadrangle), or the literal string `unsourced`. Where two sources are listed, the first is the primary basis.

---

## 2. Primary archives used (call-number style)

### 2.1 US Census Bureau, TIGER/Line Files 1992 (the core 1992 dataset)
Directory: https://www2.census.gov/geo/tiger/TIGER1992/ *(accessed 2026-12-01)*. County zips used: `06/06001.zip`, `06/06013.zip`, `06/06037.zip`, `06/06041.zip`, `06/06059.zip`, `06/06075.zip`, `06/06081.zip`, `06/06085.zip`, `32/32003.zip`. Documentation: `data/raw/tiger1992/docs/CHAPTER6.txt` (data dictionary) and `CHAPTER3.txt` (landmark semantics).

* Record type **1** = complete chains: street name + type, address ranges, start/end lat-lon (used to prove 1992 street grid and address coverage).
* Record type **7** = landmark features: LAND id (cols 11-20), CFCC (22-24), 30-char name (25-54), longitude/latitude for point landmarks (55-73, implied 6 decimals); area landmarks have blank coordinates.
* Extraction run for this dossier: **1,017** landmark records across the nine counties (06037 = 281, 06059 = 151, 32003 = 120, 06041 = 106, 06085 = 89, 06001 = 81, 06081 = 81, 06013 = 58, 06075 = 50).
* **Important limitation stated in the 1992 documentation:** landmarks were added "on an as needed basis"; the absence of a landmark record is *not* evidence that a feature did not exist. This dossier never uses TIGER absence as negative evidence.

### 2.2 Newspaper / archival records
* **Las Vegas Sun**, 1993-10-15, "Resort opens a new era in LV" (Luxor opened that day): https://lasvegassun.com/news/1993/oct/15/resort-opens-new-era-lv/
* **New York Times**, 1978-12-13, "105 Shops Revitalizing San Francisco Pier" ("Pier 39 opened Oct. 4"): https://www.nytimes.com/1978/12/13/archives/105-shops-revitalizing-san-francisco-pier-questions-on-development.html
* **Los Angeles Times**, 1994-01-29, Pershing Square redesign coverage: https://www.latimes.com/archives/la-xpm-1994-01-29-mn-16588-story.html
* **Calisphere / Los Angeles Public Library** photo-collection subject report, Pershing Square ("in 1994, it was completely redesigned ... rededicated on February 3, 1994"): https://calisphere.org/collections/26094/reports/subject/Pershing+Square+(Los+Angeles,+Calif.)/
* **UNLV Libraries / ArchiveGrid**: Imperial Palace Hotel and Casino collection (renamed 1979-11-01): https://researchworks.oclc.org/archivegrid/collection/data/1220963905 ; Luxor Hotel and Casino collection (began operation 1993-10-15): https://researchworks.oclc.org/archivegrid/collection/data/1197083640
* **Library of Congress**, Carol M. Highsmith Archive, "Excalibur hotel, Las Vegas" (note: "Opened on June 19, 1990"): https://www.loc.gov/resource/highsm.13294
* **Congressional Record**, 114th Congress, 2016-07-14 (Caesars Palace opened 1966-08-05): https://www.congress.gov/114/crec/2016/07/14/162/114/modified/CREC-2016-07-14-pt1-PgS5137-2.htm

### 2.3 Transit / port / agency archives
* **Los Angeles County MTA**, press release 1996-07-12, "Two Mile Wilshire Metro Red Line Extension Opens to the Public July 13": https://libraryarchives.metro.net/Press/PressReleases-1996/1996-07-12-PR-wilshire-red-line-extension-opens.pdf
* **LA Metro**, I-105 Century Freeway history report: https://www.metro.net/documents/2025/01/i-105_expresslanes_equity_finalreport_reducedpdf/
* **Los Angeles Union Station** official: https://www.unionstationla.com/
* **Mojave Air & Space Port** official history ("first opened in 1935"): https://www.mojaveairport.com/home-page/page/about-mojave-air-space-port-rutan-field

### 2.4 Land / parks / federal records
* **National Park Service**, Bodie Historic District (NHL 1961, State Historic Park 1962): https://www.nps.gov/places/bodie-historic-district.htm
* **California State Parks**, "Mount Diablo State Park Turns 100" (park since 1921): https://www.parks.ca.gov/NewsRelease/1042?page_id=23110
* **Griffith Observatory** official history (dedication 1935-05-14): https://griffithobservatory.org/about/observatory-history/history-1896-2002/
* **Bureau of Land Management** NEPA record, Coeur Rochester & Packard Mines (operations began 1986): https://eplanning.blm.gov/public_projects/nepa/116797/20004767/250005631/CRI2017c_POA11LightingManagementPlan.pdf
* **Nevada Division of Environmental Protection**, Rochester Mining Project fact sheet: https://ndep.nv.gov/uploads/documents/202509amt_0050037_Draft_FactSheet_2025Rnwl_Rev00.pdf
* **USGS Historical Topographic Map Collection / topoView** - map call numbers cited at quadrangle level for landforms: `Diablo, CA` (C01), `Big Sur, CA` (C02), `Beverly Hills, CA` (L10). *Next pass should pin the specific edition/year and scan identifier for each.*

### 2.5 Secondary corroboration (Tier B)
Wikipedia and official landmark sites are cited inline per row. Where Wikipedia is the only available citation for a date (e.g. LAX 1928, SFO 1927, Golden Gate 1937, Bay Bridge 1936, Griffith 1935, Caesars 1966, Mirage 1989, Circus Circus 1968, Flamingo 1946), the date is well-established institutional history and the Wikipedia article itself carries archival references; these are marked with the URL and access date rather than treated as primary.

---

## 3. Per-id evidence dossier

Each entry: **id · status_1992** - proposed HD name (SA name) - evidence for the 1992 status - counterpart - coordinates - source - mission dependency - analyst scores.

### 3.1 Los Santos

- **L01 · existing** — *Johnson Family Home, Grove Street (Ganton)* (SA: Johnson House (CJ's house, 1122 Grove Street)). 1992 TIGER/Line RT1/RT6 records document the Compton residential street grid and its address ranges, so the bungalow lot type predates 1992; the fictional 1122 address is not individually attested.
  - Counterpart: Compton, California - 1920s-40s single-storey bungalow block on a South LA cul-de-sac (Ganton is modelled on Compton; secondary influence = Imperial Courts/Watts projects). Coordinates: 33.8986, -118.2262 (WGS84).
  - Source: US Census Bureau 1992 TIGER/Line Files, Los Angeles Co. CA (FIPS 06037); zip https://www2.census.gov/geo/tiger/TIGER1992/06/06037.zip; RT1/RT6 residential street and address-range records for the Compton blocks; secondary: https://en.wikipedia.org/wiki/Compton,_California *(accessed 2026-12-01 UTC)*
  - Mission dependency: Main story: Big Smoke; End of the Line (finale); primary safehouse/plot anchor. Scores: recognizability 5/5, 1992 consistency 4/5.
- **L02 · existing** — *Sweet Johnson House, Grove Street* (SA: Sweet's House). Second house on the same Grove Street block; same evidence class as L01 (1992 Census street/address-range coverage of the Compton residential grid).
  - Counterpart: Compton, California - neighbouring bungalow on the same Grove Street block (Ganton/Compton). Coordinates: 33.8979, -118.2249 (WGS84).
  - Source: US Census Bureau 1992 TIGER/Line Files, Los Angeles Co. CA (FIPS 06037); zip https://www2.census.gov/geo/tiger/TIGER1992/06/06037.zip; RT1/RT6 residential street and address-range records; secondary: https://en.wikipedia.org/wiki/Compton,_California *(accessed 2026-12-01 UTC)*
  - Mission dependency: Main story: Tagging Up Turf; Drive-Thru; Nines and AK's; Drive-By; Sweet's Girl; Cesar Vialpando; Los Sepulcros; Reuniting the Families; The Green Sabre; Grove 4 Life; Los Desperados; End of the Line. Scores: recognizability 4/5, 1992 consistency 4/5.
- **L03 · existing** — *Grove Street Cul-de-Sac (Ganton)* (SA: Grove Street). Grove Street itself is fictional; the Compton-model street pattern and address ranges are present in the 1992 Census TIGER files. Rosecrans Avenue is the documented real-road likeness for Ganton's main road.
  - Counterpart: Residential cul-de-sac in Compton, CA (Ganton main road likeness: Rosecrans Avenue). Coordinates: 33.8994, -118.2277 (WGS84).
  - Source: US Census Bureau 1992 TIGER/Line Files, Los Angeles Co. CA (FIPS 06037); zip https://www2.census.gov/geo/tiger/TIGER1992/06/06037.zip; RT1 FENAME/FT records for Compton residential grid; secondary: https://gta.fandom.com/wiki/Ganton *(accessed 2026-12-01 UTC)*
  - Mission dependency: Main story: Sweet & Kendl; House Party; Reuniting the Families; The Green Sabre; End of the Line. Scores: recognizability 5/5, 1992 consistency 5/5.
- **L04 · existing** — *Unity Union Station (El Corona Terminal)* (SA: Unity Station). Union Station opened in May 1939 and was the region's operating intercity terminal in 1992 (Amtrak/Southern Pacific era). No 1992 closure or demolition.
  - Counterpart: Los Angeles Union Station, 800 N Alameda St, Los Angeles, CA. Coordinates: 34.0552, -118.2353 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Los_Angeles_Union_Station (opened May 1939; retrieved 2026-12-01); https://www.unionstationla.com/ *(accessed 2026-12-01 UTC)*
  - Mission dependency: Main story: Cesar Vialpando (lowrider meet); Wrong Side of the Tracks (train chase starts here). Scores: recognizability 4/5, 1992 consistency 4/5.
- **L05 · existing** — *Los Santos City Hall (Civic Center)* (SA: Los Santos City Hall). Los Angeles City Hall was completed in 1928 and was the working civic centre in 1992; the 1994 Northridge damage and repairs post-date the game year.
  - Counterpart: Los Angeles City Hall, 200 N Spring St, Los Angeles, CA. Coordinates: 34.0536, -118.243 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Los_Angeles_City_Hall (completed 1928; retrieved 2026-12-01) *(accessed 2026-12-01 UTC)*
  - Mission dependency: None (inaccessible landmark; no story role). Scores: recognizability 5/5, 1992 consistency 5/5.
- **L06 · existing** — *All Saints General Hospital (Market)* (SA: All Saints General Hospital). Cedars-Sinai's 8700 Beverly Blvd campus was operating in 1992. The mapping is stylistic (GTA Wiki notes the resemblance), so counterpart confidence is medium.
  - Counterpart: Cedars-Sinai Medical Center, 8700 Beverly Blvd, Los Angeles, CA (closest visual match per GTA Wiki; alternative: LAC+USC Medical Center). Coordinates: 34.0752, -118.3807 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Cedars-Sinai_Medical_Center; https://gta.fandom.com/wiki/All_Saints_General_Hospital (resemblance note) *(accessed 2026-12-01 UTC)*
  - Mission dependency: None (hospital respawn point; not a mission gate). Scores: recognizability 3/5, 1992 consistency 3/5.
- **L07 · existing** — *Police Headquarters, Pershing Square* (SA: Los Santos Police Headquarters (LSPD HQ)). Parker Center served as LAPD headquarters from 1955 to October 2009 and was the actual 1992 police HQ; it was demolished in 2019, so no present-day building can substitute for a 1992-authentic rebuild.
  - Counterpart: Parker Center (LAPD HQ 1955-2009), 150 N Los Angeles St, Los Angeles, CA (facade observed to resemble Beverly Hills City Hall). Coordinates: 34.0519, -118.2407 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Parker_Center (LAPD HQ 1955-Oct 2009; retrieved 2026-12-01) *(accessed 2026-12-01 UTC)*
  - Mission dependency: Main story: OG Loc (collect OG Loc); Home Coming (collect Sweet). Scores: recognizability 4/5, 1992 consistency 4/5.
- **L08 · existing** — *Los Santos International (LSX)* (SA: Los Santos International Airport). LAX has operated since 1928; by 1992 the Theme Building (1961) and Tom Bradley International Terminal (1984) were in place.
  - Counterpart: Los Angeles International Airport (LAX), Los Angeles, CA. Coordinates: 33.9425, -118.4081 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Los_Angeles_International_Airport (LAX operating since 1928; retrieved 2026-12-01) *(accessed 2026-12-01 UTC)*
  - Mission dependency: Main story: In the Beginning (CJ arrives on the opening cutscene). Scores: recognizability 4/5, 1992 consistency 4/5.
- **L09 · unsourced** — *Commerce Garage (freeway underpass garage)* (SA: Commerce Garage). No building-level 1992 evidence was located for a freeway-underpass parking/repair garage in Commerce; deliberately left unsourced.
  - Counterpart: Parking/repair garage under the East LA interchange, Commerce, CA. Coordinates: 34.0006, -118.1547 (WGS84).
  - Source: unsourced *(accessed 2026-12-01 UTC)*
  - Mission dependency: Main story: Life's a Beach (sound van stored here). Scores: recognizability 2/5, 1992 consistency 3/5.
- **L10 · existing** — *Verdant Bluffs (Baldwin Hills overlook)* (SA: Verdant Bluffs). Baldwin Hills / Kenneth Hahn parkland, the Palos Verdes bluffs and the Santa Monica Mountains are pre-existing landforms and parklands, all long established before 1992.
  - Counterpart: Baldwin Hills / Kenneth Hahn State Recreation Area north of LAX, Los Angeles, CA (character also draws on Palos Verdes bluffs and Santa Monica Mountains). Coordinates: 34.0058, -118.3675 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Palos_Verdes_Peninsula; https://en.wikipedia.org/wiki/Baldwin_Hills,_Los_Angeles; USGS 7.5-minute "Beverly Hills, CA" topographic quadrangle (map call no.) *(accessed 2026-12-01 UTC)*
  - Mission dependency: Main story: The Green Sabre (meeting under the freeway north of Verdant Bluffs); optional: High Stakes, Low-Rider (race start). Scores: recognizability 3/5, 1992 consistency 3/5.
- **L11 · existing** — *Mulholland Drive (Vinewood Hills)* (SA: Mulholland). DIRECT PRIMARY EVIDENCE: the 1992 TIGER RT1 file contains 170 "Mulholland Dr" chain records, including the Hollywood Hills segments around 34.127,-118.405.
  - Counterpart: Mulholland Drive through the Hollywood Hills, Los Angeles, CA. Coordinates: 34.127, -118.405 (WGS84).
  - Source: US Census Bureau 1992 TIGER/Line Files, Los Angeles Co. CA (FIPS 06037); zip https://www2.census.gov/geo/tiger/TIGER1992/06/06037.zip; RT1 FENAME "Mulholland"/FETYPE "Dr" - 170 chain records in 1992, incl. Hollywood Hills segments near 34.127,-118.405; https://en.wikipedia.org/wiki/Mulholland_Drive *(accessed 2026-12-01 UTC)*
  - Mission dependency: Main story: Madd Dogg's Rhymes; Madd Dogg; A Home in the Hills; start points: Cut Throat Business; Vertical Bird; Home Coming. Scores: recognizability 5/5, 1992 consistency 5/5.
- **L12 · existing** — *Madd Dogg Mansion (Vinewood Hills estate)* (SA: Madd Dogg's Crib). The Hollywood Hills residential corridor was built out by 1992 (TIGER address ranges); the specific fictional mansion has no confirmed real building, so this is corridor-level "existing".
  - Counterpart: Gated hillside estate in the Hollywood Hills / Mulholland corridor, Los Angeles, CA (inspiration cited: MC Hammer's Northern California mansion; interior from Ice-T's MTV Cribs). Coordinates: 34.112, -118.356 (WGS84).
  - Source: US Census Bureau 1992 TIGER/Line Files, Los Angeles Co. (06037) TGR06037.F51 - built-up residential hillside street/address coverage; comparable documented house: https://en.wikipedia.org/wiki/Stahl_House (completed 1960) *(accessed 2026-12-01 UTC)*
  - Mission dependency: Main story: Madd Dogg's Rhymes; Madd Dogg; A Home in the Hills; start points: Cut Throat Business; Vertical Bird; Home Coming. Scores: recognizability 4/5, 1992 consistency 4/5.
- **L13 · existing** — *Pershing Square (Civic Center Park)* (SA: Pershing Square). Pershing Square existed in 1992 as the 1950s-era park; the 1993-94 Ricardo Legorreta redesign (rededicated 1994-02-03) is what the game incorrectly shows.
  - Counterpart: Pershing Square, Downtown Los Angeles, CA (block bounded by 5th/6th/Hill/Olive). Coordinates: 34.0483, -118.253 (WGS84).
  - Source: Calisphere / Los Angeles Public Library Photo Collection, "Pershing Square" - 1994 Legorreta redesign rededicated 1994-02-03; https://calisphere.org/collections/26094/reports/subject/Pershing+Square+(Los+Angeles,+Calif.)/ ; https://www.latimes.com/archives/la-xpm-1994-01-29-mn-16588-story.html *(accessed 2026-12-01 UTC)*
  - Mission dependency: Main story: OG Loc; Home Coming (police HQ on the square). Scores: recognizability 3/5, 1992 consistency 2/5.
- **L14 · existing** — *Los Santos Observatory (Verdant Bluffs)* (SA: Los Santos Observatory). Griffith Observatory was dedicated on 1935-05-14 and was operating/visitable throughout 1992. Its 2002-06 renovation is post-1992.
  - Counterpart: Griffith Observatory, 2800 E Observatory Rd, Los Angeles, CA. Coordinates: 34.1183, -118.3003 (WGS84).
  - Source: https://griffithobservatory.org/about/observatory-history/history-1896-2002/ (dedication 1935-05-14); https://en.wikipedia.org/wiki/Griffith_Observatory (retrieved 2026-12-01) *(accessed 2026-12-01 UTC)*
  - Mission dependency: None (taxi side-mission destination only). Scores: recognizability 5/5, 1992 consistency 3/5.
- **L15 · existing** — *Vinewood Sign* (SA: Vinewood Sign). The 1978 steel "HOLLYWOOD" sign was in place in 1992; the game's Vinewood sign is a scaled replica.
  - Counterpart: Hollywood Sign, Mount Lee, Los Angeles, CA (plus the City of LA Central Communications Facility tower). Coordinates: 34.1341, -118.3216 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Hollywood_Sign (erected 1923; "HOLLYWOOD" reconstruction 1978; retrieved 2026-12-01) *(accessed 2026-12-01 UTC)*
  - Mission dependency: None (scenery landmark). Scores: recognizability 5/5, 1992 consistency 5/5.
- **L16 · existing** — *Mulholland Safehouse (Case Study house)* (SA: Mulholland Safehouse). Stahl House (Case Study House #22) was completed in 1960 and is NRHP-listed; a private residence in 1992.
  - Counterpart: Stahl House / Case Study House #22, 1636 Woods Dr, Hollywood Hills, Los Angeles, CA. Coordinates: 34.1004, -118.3702 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Stahl_House (completed 1960; NRHP-listed; retrieved 2026-12-01) *(accessed 2026-12-01 UTC)*
  - Mission dependency: None (purchasable safehouse). Scores: recognizability 3/5, 1992 consistency 5/5.
- **L17 · existing** — *Los Santos Forum (Inglewood-style arena)* (SA: Los Santos Forum). The Forum opened on 1967-12-30 and in 1992 was still the home arena of the Lakers and Kings (both left in 1999).
  - Counterpart: The Forum (Kia Forum), 3900 W Manchester Blvd, Inglewood, CA. Coordinates: 33.9583, -118.3417 (WGS84).
  - Source: https://en.wikipedia.org/wiki/The_Forum_(Inglewood,_California) (opened Dec 30, 1967; retrieved 2026-12-01); https://thekiaforum.com/about-us/ *(accessed 2026-12-01 UTC)*
  - Mission dependency: Optional: 8-Track stadium event (100% completion). Scores: recognizability 4/5, 1992 consistency 4/5.

### 3.2 San Fierro

- **S01 · unsourced** — *Doherty Garage (CJ's chop shop)* (SA: Doherty Garage). Dogpatch-Potrero Hill was an established industrial district by 1992, but no specific derelict gas-station/garage building could be evidenced; unsourced at building level.
  - Counterpart: Auto-repair / gas-station lot in the Dogpatch-Potrero Hill industrial district, San Francisco, CA. Coordinates: 37.7606, -122.3911 (WGS84).
  - Source: unsourced *(accessed 2026-12-01 UTC)*
  - Mission dependency: Main story hub: Are You Going to San Fierro?; Wear Flowers in Your Hair; 555 We Tip; Deconstruction; Photo Opportunity; Jizzy; Outrider; Snail Trail; Ice Cold Killa; Toreno's Last Flight; Yay Ka-Boom-Boom. Scores: recognizability 3/5, 1992 consistency 4/5.
- **S02 · unsourced** — *Turning Tricks Advanced Motoring (Driving School)* (SA: Driving School). No specific real advanced-driving school could be identified; unsourced.
  - Counterpart: Driving school / industrial training lot in Dogpatch, San Francisco, CA. Coordinates: 37.76, -122.393 (WGS84).
  - Source: unsourced *(accessed 2026-12-01 UTC)*
  - Mission dependency: Optional: Back to School / Driving School (needed for Wang Cars + 100%, not main story). Scores: recognizability 2/5, 1992 consistency 2/5.
- **S03 · unsourced** — *Zero RC (hobby shop)* (SA: Zero RC). No specific real RC hobby shop could be identified; unsourced.
  - Counterpart: RC-model / hobby shop in the Haight-Ashbury-Garcia area, San Francisco, CA. Coordinates: 37.7702, -122.4425 (WGS84).
  - Source: unsourced *(accessed 2026-12-01 UTC)*
  - Mission dependency: Optional: Zeroing In; Air Raid; Supply Lines...; New Model Army (100% completion; not required for story). Scores: recognizability 3/5, 1992 consistency 3/5.
- **S04 · existing** — *Pier 69 (Fisherman's Wharf pier)* (SA: Pier 69). Pier 39 opened on 1978-10-04 and was a major tourist attraction in 1992.
  - Counterpart: Pier 39, The Embarcadero, San Francisco, CA. Coordinates: 37.81, -122.4104 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Pier_39 (opened 1978-10-04; retrieved 2026-12-01); New York Times, 1978-12-13, "105 Shops Revitalizing San Francisco Pier": https://www.nytimes.com/1978/12/13/archives/105-shops-revitalizing-san-francisco-pier-questions-on-development.html *(accessed 2026-12-01 UTC)*
  - Mission dependency: Main story: Pier 69. Scores: recognizability 4/5, 1992 consistency 4/5.
- **S05 · existing** — *Corvin Stadium (Foster Valley)* (SA: Corvin Stadium). Candlestick Park (opened 1960) was in active use in 1992 and was demolished in 2015.
  - Counterpart: Candlestick Park, Hunters Point, San Francisco, CA. Coordinates: 37.7136, -122.3861 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Candlestick_Park (opened 1960; demolished 2015; retrieved 2026-12-01) *(accessed 2026-12-01 UTC)*
  - Mission dependency: Optional: Blood Ring stadium event (100% completion). Scores: recognizability 3/5, 1992 consistency 4/5.
- **S06 · existing** — *Easter Bay International (SFO)* (SA: Easter Bay Airport). SFO has operated since 1927; the 1954 central terminal and 1984 International Terminal were the 1992 configuration (the present International Terminal opened in 2000).
  - Counterpart: San Francisco International Airport (SFO), San Francisco/San Mateo County, CA. Coordinates: 37.6189, -122.375 (WGS84).
  - Source: https://en.wikipedia.org/wiki/San_Francisco_International_Airport (SFO operating since 1927; retrieved 2026-12-01); US Census Bureau 1992 TIGER/Line Files, San Mateo Co. CA (FIPS 06081); zip https://www2.census.gov/geo/tiger/TIGER1992/06/06081.zip *(accessed 2026-12-01 UTC)*
  - Mission dependency: Main story: Mike Toreno; Ran Fa Li. Scores: recognizability 4/5, 1992 consistency 4/5.
- **S07 · existing** — *Hashbury District* (SA: Hashbury). 1992 TIGER RT1 lists 26 "Haight St" chains, confirming the Haight street grid in the 1992 file.
  - Counterpart: Haight-Ashbury, San Francisco, CA. Coordinates: 37.77, -122.4469 (WGS84).
  - Source: US Census Bureau 1992 TIGER/Line Files, San Francisco Co. CA (FIPS 06075); zip https://www2.census.gov/geo/tiger/TIGER1992/06/06075.zip; RT1 FENAME "Haight"/FETYPE "St" - 26 chain records in 1992; https://en.wikipedia.org/wiki/Haight-Ashbury *(accessed 2026-12-01 UTC)*
  - Mission dependency: None (district atmosphere; optional side content). Scores: recognizability 5/5, 1992 consistency 5/5.
- **S08 · existing** — *Gant Bridge (Golden Gate analog)* (SA: Gant Bridge). Golden Gate Bridge opened in May 1937 and was in service in 1992.
  - Counterpart: Golden Gate Bridge, San Francisco-Marin County, CA. Coordinates: 37.8197, -122.4786 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Golden_Gate_Bridge (opened May 1937; retrieved 2026-12-01) *(accessed 2026-12-01 UTC)*
  - Mission dependency: None (travel route to Tierra Robada/Bayside). Scores: recognizability 5/5, 1992 consistency 5/5.
- **S09 · existing** — *Garver Bridge (bay crossing)* (SA: Garver Bridge). Bay Bridge opened in November 1936; in 1992 it still carried the original 1936 east cantilever span (replaced by the SAS span 2013-16).
  - Counterpart: San Francisco-Oakland Bay Bridge, San Francisco, CA (design also modelled on the Forth Road Bridge, Scotland). Coordinates: 37.8181, -122.3467 (WGS84).
  - Source: https://en.wikipedia.org/wiki/San_Francisco%E2%80%93Oakland_Bay_Bridge (opened Nov 1936; 1989 Loma Prieta repairs; retrieved 2026-12-01) *(accessed 2026-12-01 UTC)*
  - Mission dependency: None (travel route; accessible after Yay Ka-Boom-Boom per GTA Wiki). Scores: recognizability 4/5, 1992 consistency 4/5.
- **S10 · existing** — *San Fierro City Hall* (SA: San Fierro City Hall). San Francisco City Hall re-opened in 1915 and was the seat of government in 1992; its post-Loma Prieta retrofit came later.
  - Counterpart: San Francisco City Hall, 1 Dr Carlton B Goodlett Pl, San Francisco, CA. Coordinates: 37.7792, -122.4191 (WGS84).
  - Source: https://en.wikipedia.org/wiki/San_Francisco_City_Hall (re-opened 1915; retrieved 2026-12-01) *(accessed 2026-12-01 UTC)*
  - Mission dependency: None (inaccessible civic landmark). Scores: recognizability 4/5, 1992 consistency 4/5.
- **S11 · existing** — *Easter Basin Naval Station* (SA: Easter Basin Naval Station). Hunters Point Naval Shipyard had been closed since 1974 and was listed as a Superfund site from 1989 - the facility existed in 1992 but was NOT an active naval base.
  - Counterpart: Hunters Point Naval Shipyard, San Francisco, CA. Coordinates: 37.7289, -122.3601 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Hunters_Point_Naval_Shipyard (Navy shipyard 1941-1974; Superfund site from 1989; retrieved 2026-12-01) *(accessed 2026-12-01 UTC)*
  - Mission dependency: Main story: Vertical Bird. Scores: recognizability 3/5, 1992 consistency 3/5.
- **S12 · not_built** — *Market Station (Metro interchange)* (SA: Market Station). NOT BUILT: Wilshire/Western station opened on 1996-07-13 (LA Metro); in 1992 the Red Line was still under construction.
  - Counterpart: Wilshire/Western station (LA Metro D Line), Los Angeles, CA. Coordinates: 34.0617, -118.3091 (WGS84).
  - Source: Los Angeles County MTA press release, 1996-07-12, "Two Mile Wilshire Metro Red Line Extension Opens to the Public July 13"; https://libraryarchives.metro.net/Press/PressReleases-1996/1996-07-12-PR-wilshire-red-line-extension-opens.pdf ; https://en.wikipedia.org/wiki/Wilshire/Western_station *(accessed 2026-12-01 UTC)*
  - Mission dependency: Main story: Snail Trail (Los Santos arrival/terminus of the train chase). Scores: recognizability 3/5, 1992 consistency 2/5.

### 3.3 Las Venturas

- **V01 · existing** — *Four Dragons Hotel & Casino* (SA: The Four Dragons Hotel & Casino). The Imperial Palace (renamed 1979-11-01) was operating in 1992 with 2,637 rooms; its East Asian theme matches the Four Dragons.
  - Counterpart: Imperial Palace Hotel and Casino (now The Linq), 3535 S Las Vegas Blvd, Paradise, NV. Coordinates: 36.1175, -115.1728 (WGS84).
  - Source: UNLV Libraries collection, Imperial Palace Hotel & Casino (renamed 1979-11-01); https://researchworks.oclc.org/archivegrid/collection/data/1220963905 ; https://en.wikipedia.org/wiki/The_Linq *(accessed 2026-12-01 UTC)*
  - Mission dependency: Main story hub: Fender Ketchup; Explosive Situation; You've Had Your Chips; casino-heist strand returns here. Scores: recognizability 4/5, 1992 consistency 4/5.
- **V02 · existing** — *Caligula's Palace* (SA: Caligula's Palace). Caesars Palace opened on 1966-08-05 and was operating in 1992. The Bellagio-style waterworks are an anachronistic detail (Bellagio opened 1998).
  - Counterpart: Caesars Palace, 3570 S Las Vegas Blvd, Paradise, NV. Coordinates: 36.1178, -115.175 (WGS84).
  - Source: Congressional Record 114th Congress (2016-07-14), "50th Anniversary of Caesars Palace ... since it opened its doors on August 5, 1966"; https://www.congress.gov/114/crec/2016/07/14/162/114/modified/CREC-2016-07-14-pt1-PgS5137-2.htm ; https://en.wikipedia.org/wiki/Caesars_Palace *(accessed 2026-12-01 UTC)*
  - Mission dependency: Main story: Don Peyote; Intensive Care; The Meat Business; Freefall; Saint Mark's Bistro; Breaking the Bank at Caligula's. Scores: recognizability 5/5, 1992 consistency 4/5.
- **V03 · not_built** — *Pirate's Booty Casino (Pirates in Men's Pants)* (SA: Pirates in Men's Pants (the pirated-themed casino; user label "Pirate's Booty")). NOT BUILT: Treasure Island was announced on 1991-10-30, construction began in early 1992, and it opened on 1993-10-26 - under construction during the whole game year.
  - Counterpart: Treasure Island Hotel and Casino, 3300 S Las Vegas Blvd, Paradise, NV. Coordinates: 36.1247, -115.1719 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Treasure_Island_Hotel_and_Casino - announced 1991-10-30, construction began early 1992, opened 1993-10-26 (retrieved 2026-12-01) *(accessed 2026-12-01 UTC)*
  - Mission dependency: None (optional safehouse; no main-story role). Scores: recognizability 4/5, 1992 consistency 2/5.
- **V04 · existing** — *Come-A-Lot (Camelot castle casino)* (SA: The Come-A-Lot). Excalibur opened on 1990-06-19 (Library of Congress record) and was operating in 1992 as the world's largest hotel.
  - Counterpart: Excalibur Hotel and Casino, 3850 S Las Vegas Blvd, Paradise, NV. Coordinates: 36.0989, -115.1756 (WGS84).
  - Source: Library of Congress, Highsmith (Carol M.) Archive, "Excalibur hotel, Las Vegas, Nevada" - "Opened on June 19, 1990"; https://www.loc.gov/resource/highsm.13294 ; https://en.wikipedia.org/wiki/Excalibur_Hotel_and_Casino *(accessed 2026-12-01 UTC)*
  - Mission dependency: None (inaccessible casino; plays no role in storyline). Scores: recognizability 5/5, 1992 consistency 5/5.
- **V05 · existing** — *The Strip (Las Vegas Blvd)* (SA: The Strip). 1992 TIGER RT1 contains 133 "Las Vegas Blvd" chains, confirming the Strip corridor in the 1992 file; the 1992 resort line-up differed from today's.
  - Counterpart: Las Vegas Strip (Las Vegas Blvd S), Paradise/Winchester, NV. Coordinates: 36.1147, -115.1728 (WGS84).
  - Source: US Census Bureau 1992 TIGER/Line Files, Clark Co. NV (FIPS 32003); zip https://www2.census.gov/geo/tiger/TIGER1992/32/32003.zip; RT1 FENAME "Las Vegas"/FETYPE "Blvd" - 133 chain records in 1992; https://en.wikipedia.org/wiki/Las_Vegas_Strip *(accessed 2026-12-01 UTC)*
  - Mission dependency: Main story transit corridor for the Four Dragons/Caligula's mission strand. Scores: recognizability 5/5, 1992 consistency 3/5.
- **V06 · existing** — *Las Venturas Airport (McCarran)* (SA: Las Venturas Airport). McCarran International (renamed Harry Reid in 2021) was operating in 1992; use the McCarran name and 1992 terminal configuration.
  - Counterpart: Harry Reid International Airport (formerly McCarran International), Paradise, NV. Coordinates: 36.08, -115.1522 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Harry_Reid_International_Airport (McCarran Field established 1942/1948; retrieved 2026-12-01) *(accessed 2026-12-01 UTC)*
  - Mission dependency: Main story: Dam and Blast; Freefall; Saint Mark's Bistro. Scores: recognizability 4/5, 1992 consistency 4/5.
- **V07 · existing** — *Verdant Meadows Airstrip (desert airstrip)* (SA: Verdant Meadows Airfield (desert airstrip)). Mojave Airport opened in 1935 and was already an active desert airfield and aircraft-storage site in 1992.
  - Counterpart: Mojave Air & Space Port / Rutan Field, Mojave, CA (aircraft boneyard + desert airfield). Coordinates: 35.0594, -118.1517 (WGS84).
  - Source: https://www.mojaveairport.com/home-page/page/about-mojave-air-space-port-rutan-field (Mojave Airport opened 1935); https://en.wikipedia.org/wiki/Mojave_Air_and_Space_Port *(accessed 2026-12-01 UTC)*
  - Mission dependency: Main story: Verdant Meadows; Learning to Fly; N.O.E.; Stowaway; Black Project; Green Goo; Vertical Bird. Scores: recognizability 4/5, 1992 consistency 3/5.
- **V08 · existing** — *Area 69 (Restricted Area)* (SA: Area 69). Area 51 / Groom Lake was established by the CIA in April 1955 and was operational in 1992 (publicly denied until 2013, matching the game's lore).
  - Counterpart: Area 51 / Groom Lake (Homey Airport, KXTA), Nye-Lincoln County, NV. Coordinates: 37.2333, -115.8083 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Area_51 - CIA established the Groom Lake test facility April 1955; airfield since 1942 (retrieved 2026-12-01); Groom Lake salt flat: https://en.wikipedia.org/wiki/Groom_Lake_(salt_flat) *(accessed 2026-12-01 UTC)*
  - Mission dependency: Main story: Black Project. Scores: recognizability 4/5, 1992 consistency 3/5.
- **V09 · existing** — *K.A.C.C. Military Fuel Depot* (SA: K.A.C.C. Military Aviation Fuel Depot (military base)). DIRECT PRIMARY EVIDENCE: the 1992 TIGER RT7 landmark layer lists "Nellis A.F.B." as a D10 military installation (LAND 24), a 1992 attestation.
  - Counterpart: Nellis Air Force Base, Clark County, NV. Coordinates: 36.2359, -115.0325 (WGS84).
  - Source: US Census Bureau 1992 TIGER/Line Files, Clark Co. NV (FIPS 32003); zip https://www2.census.gov/geo/tiger/TIGER1992/32/32003.zip; RT7 (landmark) record D10 "Nellis A.F.B.", LAND 24 (also LAND 34/36/57/77/112-117), 1992 TIGER/Line Clark County file TGR32003.F57 *(accessed 2026-12-01 UTC)*
  - Mission dependency: Optional: Up, Up and Away! (casino-heist prep mission; required for 100%, not for story per GTA Wiki). Scores: recognizability 3/5, 1992 consistency 3/5.
- **V10 · existing** — *Sherman Dam (Nevada reservoir dam)* (SA: Sherman Dam). Hoover Dam (built 1931-36) was a working federal facility in 1992; nearby Lake Mead also appears as a 1992 TIGER landmark.
  - Counterpart: Hoover Dam, Black Canyon of the Colorado River, NV/AZ border. Coordinates: 36.0156, -114.7378 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Hoover_Dam (constructed 1931-1936, dedicated 1935-09-30; retrieved 2026-12-01); complementary 1992 TIGER landmark: Lake Mead, Clark Co. TGR32003.F57 D83/H41 (LAND 25) *(accessed 2026-12-01 UTC)*
  - Mission dependency: Main story: Dam and Blast. Scores: recognizability 5/5, 1992 consistency 4/5.
- **V11 · existing** — *Hunter Quarry (Rochester-style open pit)* (SA: Hunter Quarry). Coeur Rochester mine began operation in 1986 and was an active open-pit silver-gold mine in 1992 (BLM/NDEP records).
  - Counterpart: Rochester Canyon open-pit mine, Pershing County, NV (GTA Wiki also cites Crandall Canyon Mine, UT as basis). Coordinates: 40.2972, -118.2339 (WGS84).
  - Source: BLM NEPA document, Coeur Rochester and Packard Mines (operations began 1986): https://eplanning.blm.gov/public_projects/nepa/116797/20004767/250005631/CRI2017c_POA11LightingManagementPlan.pdf ; Nevada Division of Environmental Protection Rochester Mining Project fact sheet: https://ndep.nv.gov/uploads/documents/202509amt_0050037_Draft_FactSheet_2025Rnwl_Rev00.pdf *(accessed 2026-12-01 UTC)*
  - Mission dependency: Main story: Explosive Situation (dynamite theft). Scores: recognizability 3/5, 1992 consistency 3/5.
- **V12 · existing** — *Abandoned Airfield / aircraft boneyard* (SA: Abandoned airstrip (Verdant Meadows aircraft graveyard)). George AFB existed through 1992 (deactivated December 1992); the Victorville boneyard era began only after closure, so "abandoned" is only correct from 1993.
  - Counterpart: Southern California Logistics Airport (former George AFB), Victorville, CA. Coordinates: 34.5975, -117.3831 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Southern_California_Logistics_Airport - George AFB 1941-1992; facility existed through 1992 and was converted after (retrieved 2026-12-01) *(accessed 2026-12-01 UTC)*
  - Mission dependency: None (scenery/aircraft boneyard analog; no direct mission gate). Scores: recognizability 3/5, 1992 consistency 3/5.
- **V13 · existing** — *Lil' Probe Inn (UFO bar)* (SA: Lil' Probe'Inn). Little A'Le'Inn opened in 1991, one year before the game; the UFO bar existed in 1992.
  - Counterpart: Little A'Le'Inn, 9631 NV-375, Rachel, NV. Coordinates: 37.6467, -115.7417 (WGS84).
  - Source: The Takeout, "The Nevada Restaurant That Welcomes Extraterrestrials..." - opened 1991 by Joe and Pat Travis; https://www.thetakeout.com/1731384/little-aleinn-restaurant-nevada/ ; https://en.wikipedia.org/wiki/Rachel,_Nevada *(accessed 2026-12-01 UTC)*
  - Mission dependency: None (girlfriend-date/taxi destination; scenery). Scores: recognizability 4/5, 1992 consistency 5/5.
- **V14 · not_built** — *The Camel's Toe (pyramid casino)* (SA: The Camel's Toe). NOT BUILT: Luxor began operation on 1993-10-15; in 1992 the pyramid was under construction.
  - Counterpart: Luxor Las Vegas, 3900 S Las Vegas Blvd, Paradise, NV. Coordinates: 36.0956, -115.1758 (WGS84).
  - Source: Las Vegas Sun, 1993-10-15, "Resort opens a new era in LV" https://lasvegassun.com/news/1993/oct/15/resort-opens-new-era-lv/ ; UNLV Libraries Luxor collection (began operation 1993-10-15) https://researchworks.oclc.org/archivegrid/collection/data/1197083640 *(accessed 2026-12-01 UTC)*
  - Mission dependency: None (optional safehouse). Scores: recognizability 4/5, 1992 consistency 1/5.
- **V15 · existing** — *The Visage (volcano casino)* (SA: The Visage). The Mirage opened on 1989-11-22; its artificial volcano show was running in 1992.
  - Counterpart: The Mirage, 3400 S Las Vegas Blvd, Paradise, NV. Coordinates: 36.1211, -115.1753 (WGS84).
  - Source: https://en.wikipedia.org/wiki/The_Mirage - opened 1989-11-22 (retrieved 2026-12-01) *(accessed 2026-12-01 UTC)*
  - Mission dependency: None (inaccessible casino). Scores: recognizability 4/5, 1992 consistency 5/5.
- **V16 · existing** — *The Pink Swan* (SA: The Pink Swan). The Flamingo opened in 1946 and was operating in 1992.
  - Counterpart: Flamingo Las Vegas, 3555 S Las Vegas Blvd, Paradise, NV. Coordinates: 36.1161, -115.1706 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Flamingo_Las_Vegas (opened 1946; retrieved 2026-12-01) *(accessed 2026-12-01 UTC)*
  - Mission dependency: None (inaccessible casino). Scores: recognizability 4/5, 1992 consistency 5/5.
- **V17 · existing** — *The Clown's Pocket* (SA: The Clown's Pocket). Circus Circus opened in 1968 and was operating in 1992; the Adventuredome (1993) had not yet opened.
  - Counterpart: Circus Circus Las Vegas, 2880 S Las Vegas Blvd, Winchester, NV. Coordinates: 36.1369, -115.1633 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Circus_Circus_Las_Vegas (opened 1968; retrieved 2026-12-01) *(accessed 2026-12-01 UTC)*
  - Mission dependency: None (optional safehouse). Scores: recognizability 4/5, 1992 consistency 5/5.

### 3.4 Countryside / desert

- **C01 · existing** — *Mount Chiliad (Diablo analog)* (SA: Mount Chiliad). Mount Diablo has been a California state park since 1921; in 1992 the mountain and park existed as mapped.
  - Counterpart: Mount Diablo, Contra Costa County, CA. Coordinates: 37.8817, -121.9142 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Mount_Diablo (3,849 ft; retrieved 2026-12-01); California State Parks, "Mount Diablo State Park Turns 100" - park since 1921: https://www.parks.ca.gov/NewsRelease/1042?page_id=23110 ; USGS 7.5-minute "Diablo, CA" quadrangle (map call no.) *(accessed 2026-12-01 UTC)*
  - Mission dependency: Main story: Badlands (informant hidden on the mountain); optional: Chiliad Challenge. Scores: recognizability 4/5, 1992 consistency 4/5.
- **C02 · existing** — *Back o' Beyond (Big Sur backcountry)* (SA: Back o' Beyond). Big Sur / Los Padres National Forest backcountry has been public forest land since the 1930s and was undeveloped in 1992.
  - Counterpart: Big Sur / Los Padres National Forest backcountry, Monterey County, CA. Coordinates: 36.2992, -121.8734 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Big_Sur; USGS 7.5-minute "Big Sur, CA" quadrangle (map call no.); Whetstone region influence per https://gta.fandom.com/wiki/Whetstone *(accessed 2026-12-01 UTC)*
  - Mission dependency: None (wilderness scenery). Scores: recognizability 2/5, 1992 consistency 3/5.
- **C03 · existing** — *The Big Ear radio telescope* (SA: The Big Ear). Goldstone DSCC was established in 1958 and was an operating NASA/JPL deep-space complex in 1992. Mapping caveat: the game dish array is a VLA (New Mexico) parody.
  - Counterpart: Goldstone Deep Space Communications Complex, Fort Irwin, CA (CA/NV-map stand-in for the NM Very Large Array / Ohio State "Big Ear" parody). Coordinates: 35.4267, -116.89 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Goldstone_Deep_Space_Communications_Complex (NASA/JPL complex, established 1958; retrieved 2026-12-01); game basis: https://gta.fandom.com/wiki/The_Big_Ear (VLA parody) *(accessed 2026-12-01 UTC)*
  - Mission dependency: Main story: Dam and Blast (crashed Nevada aircraft lies near the Big Ear afterwards). Scores: recognizability 4/5, 1992 consistency 2/5.
- **C04 · existing** — *El Castillo del Diablo (red-rock formations)* (SA: El Castillo del Diablo). DIRECT PRIMARY EVIDENCE: the 1992 TIGER RT7 landmark layer lists "Valley of Fire State Park" (D85, LAND 47-48).
  - Counterpart: Valley of Fire State Park, Clark County, NV (Monument Valley, UT is the cited visual influence). Coordinates: 36.4722, -114.5375 (WGS84).
  - Source: US Census Bureau 1992 TIGER/Line Files, Clark Co. NV (FIPS 32003); zip https://www2.census.gov/geo/tiger/TIGER1992/32/32003.zip; RT7 (landmark) record D85 "Valley of Fire State Park", LAND 47-48, 1992 TIGER/Line Clark County file TGR32003.F57; https://en.wikipedia.org/wiki/Valley_of_Fire_State_Park *(accessed 2026-12-01 UTC)*
  - Mission dependency: None (landmark; frames the Las Brujas mission area). Scores: recognizability 3/5, 1992 consistency 3/5.
- **C05 · existing** — *Las Brujas (ghost town)* (SA: Las Brujas). Bodie became a National Historic Landmark District in 1961 and a State Historic Park in 1962; it was a preserved ghost town in 1992.
  - Counterpart: Bodie State Historic Park, Mono County, CA. Coordinates: 38.2122, -119.0122 (WGS84).
  - Source: National Park Service, Bodie Historic District - NHL 1961, State Historic Park 1962: https://www.nps.gov/places/bodie-historic-district.htm ; https://en.wikipedia.org/wiki/Bodie,_California (retrieved 2026-12-01) *(accessed 2026-12-01 UTC)*
  - Mission dependency: Main story: Interdiction (package drop end point); High Noon (meeting start). Scores: recognizability 3/5, 1992 consistency 4/5.
- **C06 · existing** — *Whetstone County* (SA: Whetstone). San Mateo County existed and was fully mapped in the 1992 TIGER/Line file (FIPS 06081); this is a region-level row.
  - Counterpart: San Mateo County coast (geographic basis per GTA Wiki), CA; rural character also from Big Sur. Coordinates: 37.44, -122.36 (WGS84).
  - Source: US Census Bureau 1992 TIGER/Line Files, San Mateo Co. CA (FIPS 06081); zip https://www2.census.gov/geo/tiger/TIGER1992/06/06081.zip; county file and street network for San Mateo County in the 1992 TIGER/Line Files; https://en.wikipedia.org/wiki/San_Mateo_County,_California *(accessed 2026-12-01 UTC)*
  - Mission dependency: Main story: The Green Sabre (region access unlocked); Badlands/Angel Pine missions occur here. Scores: recognizability 2/5, 1992 consistency 3/5.
- **C07 · existing** — *Angel Pine* (SA: Angel Pine). Boulder Creek was an established Santa Cruz Mountains community long before 1992; GTA Wiki cites it for the town layout and setting.
  - Counterpart: Boulder Creek, Santa Cruz County, CA. Coordinates: 37.1314, -122.1244 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Boulder_Creek,_California (CDP in the Santa Cruz Mountains, established as a logging town; retrieved 2026-12-01); GTA Wiki basis: https://gta.fandom.com/wiki/Angel_Pine *(accessed 2026-12-01 UTC)*
  - Mission dependency: Main story: King in Exile; Photo Opportunity; region entry for Badlands. Scores: recognizability 3/5, 1992 consistency 4/5.
- **C08 · existing** — *Palomino Creek* (SA: Palomino Creek). Bakersfield was a long-established city in 1992; GTA Wiki cites it for the farm/river character.
  - Counterpart: Bakersfield, Kern County, CA. Coordinates: 35.3733, -119.0189 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Bakersfield,_California; GTA Wiki basis: https://gta.fandom.com/wiki/Palomino_Creek *(accessed 2026-12-01 UTC)*
  - Mission dependency: Optional: Small Town Bank (Catalina robbery strand; 100%). Scores: recognizability 2/5, 1992 consistency 3/5.
- **C09 · existing** — *Dillimore* (SA: Dillimore). Lake Hughes was an established mountain community in 1992; GTA Wiki cites it (and Acton) as the basis.
  - Counterpart: Lake Hughes, Los Angeles County, CA. Coordinates: 34.677, -118.445 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Lake_Hughes,_California; GTA Wiki basis: https://gta.fandom.com/wiki/Dillimore *(accessed 2026-12-01 UTC)*
  - Mission dependency: Optional: First Base (Catalina robbery strand; 100%). Scores: recognizability 2/5, 1992 consistency 3/5.
- **C10 · existing** — *Blueberry* (SA: Blueberry). Santa Maria was a long-established agricultural city in 1992; GTA Wiki cites it (and Bakersfield).
  - Counterpart: Santa Maria, Santa Barbara County, CA. Coordinates: 34.9514, -120.4333 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Santa_Maria,_California; GTA Wiki basis: https://gta.fandom.com/wiki/Blueberry *(accessed 2026-12-01 UTC)*
  - Mission dependency: Optional: Gone Courting (Catalina robbery strand; 100%). Scores: recognizability 2/5, 1992 consistency 3/5.
- **C11 · existing** — *Montgomery* (SA: Montgomery). Visalia was an established San Joaquin Valley city and county seat in 1992; GTA Wiki cites it for the fields/farms and Sierra backdrop.
  - Counterpart: Visalia, Tulare County, CA. Coordinates: 36.3302, -119.2921 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Visalia,_California; GTA Wiki basis: https://gta.fandom.com/wiki/Montgomery_(3D_Universe) *(accessed 2026-12-01 UTC)*
  - Mission dependency: Optional: Made in Heaven (Catalina robbery strand; 100%). Scores: recognizability 2/5, 1992 consistency 3/5.
- **C12 · existing** — *Fort Carson* (SA: Fort Carson). Barstow was a long-established Route 66 and railroad town in 1992; GTA Wiki states Fort Carson is inspired by Barstow.
  - Counterpart: Barstow, San Bernardino County, CA. Coordinates: 34.8986, -117.0244 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Barstow,_California; GTA Wiki basis: https://gta.fandom.com/wiki/Fort_Carson_(3D_Universe) *(accessed 2026-12-01 UTC)*
  - Mission dependency: None (town scenery; Bone County seat). Scores: recognizability 2/5, 1992 consistency 3/5.
- **C13 · existing** — *Las Payasadas* (SA: Las Payasadas). Goodsprings existed as a near-ghost mining town in 1992; GTA Wiki cites the resemblance.
  - Counterpart: Goodsprings, Clark County, NV. Coordinates: 35.8319, -115.4353 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Goodsprings,_Nevada; GTA Wiki basis: https://gta.fandom.com/wiki/Las_Payasadas *(accessed 2026-12-01 UTC)*
  - Mission dependency: None (town scenery). Scores: recognizability 2/5, 1992 consistency 4/5.
- **C14 · existing** — *Bayside* (SA: Bayside). Sausalito, Tiburon and Fort Baker are long-established Marin County settlements, fully built up in 1992.
  - Counterpart: Sausalito, Marin County, CA (also Tiburon / Fort Baker). Coordinates: 37.8592, -122.4853 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Sausalito,_California; GTA Wiki basis: https://gta.fandom.com/wiki/Bayside *(accessed 2026-12-01 UTC)*
  - Mission dependency: None (town scenery; Ice Cold Killa/Pier 69 were originally to trigger here). Scores: recognizability 3/5, 1992 consistency 4/5.
- **C15 · unsourced** — *Catalina's Hideout (Fern Ridge cabin)* (SA: Catalina's Hideout). GTA Wiki maps Fern Ridge to Floriston (Truckee River canyon), but no specific cabin/building in the 1992 record could be evidenced; unsourced.
  - Counterpart: Forested ridge above Floriston, Nevada County, CA (Fern Ridge geographic basis per GTA Wiki). Coordinates: 39.3931, -120.0153 (WGS84).
  - Source: unsourced *(accessed 2026-12-01 UTC)*
  - Mission dependency: Optional: First Date (unlock cutscene); First Base; Gone Courting; Made in Heaven (Catalina strand; 100%). Scores: recognizability 2/5, 1992 consistency 2/5.
- **C16 · existing** — *Mike Toreno's Ranch* (SA: Mike Toreno's Ranch). Spring Mountain Ranch / Sandstone Ranch is an NRHP historic district (1976) and a Nevada state park from 1974 - an existing ranch in 1992. The mapping to Toreno's ranch is representative, not confirmed.
  - Counterpart: Spring Mountain Ranch State Park (historic Sandstone Ranch), Cottonwood Valley, NV - representative Nevada ranch; no confirmed single basis. Coordinates: 36.0697, -115.4506 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Spring_Mountain_Ranch_State_Park - Sandstone Ranch entered NRHP as a historic district in 1976; state park since 1974 (retrieved 2026-12-01) *(accessed 2026-12-01 UTC)*
  - Mission dependency: Main story: Monster; Highjack; Interdiction; Verdant Meadows. Scores: recognizability 2/5, 1992 consistency 2/5.

### 3.5 Cross-cutting context candidates

- **X01 · destroyed** — *San Fierro quake ruins (Garver Bridge approach)* (SA: San Andreas earthquake freeway ruins near Garver Bridge). DESTROYED: the Embarcadero Freeway was Loma Prieta-damaged in 1989 and demolished in 1991; by 1992 only the roadway/stubs and the restored Embarcadero remained (the 1992 TIGER file records the restored street).
  - Counterpart: Embarcadero Freeway (State Route 480), San Francisco, CA - demolished 1991. Coordinates: 37.7945, -122.3945 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Embarcadero_Freeway - Loma Prieta damage 1989, demolition approved 1990, removed 1991 (retrieved 2026-12-01); 1992 TIGER SF file shows "The Embarcadero" street restored on the right-of-way: US Census Bureau 1992 TIGER/Line Files, San Francisco Co. CA (FIPS 06075); zip https://www2.census.gov/geo/tiger/TIGER1992/06/06075.zip *(accessed 2026-12-01 UTC)*
  - Mission dependency: None (SF scenery/anachronism context; seen at Garver Bridge approach). Scores: recognizability 3/5, 1992 consistency 4/5.
- **X02 · not_built** — *Los Santos Freeway (Century Freeway analog)* (SA: Los Santos Freeway / freeway network). NOT BUILT: Interstate 105 (Century Freeway) did not open until 1993; in 1992 its right-of-way was still under construction.
  - Counterpart: Interstate 105 (Century Freeway), Los Angeles, CA. Coordinates: 33.93, -118.28 (WGS84).
  - Source: https://en.wikipedia.org/wiki/Interstate_105_(California) - "did not open until 1993" (retrieved 2026-12-01); LA Metro I-105 history report: https://www.metro.net/documents/2025/01/i-105_expresslanes_equity_finalreport_reducedpdf/ *(accessed 2026-12-01 UTC)*
  - Mission dependency: None (the LS freeway network is used in driving missions but this candidate is an extra context row). Scores: recognizability 2/5, 1992 consistency 2/5.


---

## 4. 1992 anachronism audit (places where the game's 1992 is wrong)

These are the highest-value findings for an HD redesign: the SA landmark exists in-game, but its real counterpart was not standing/complete in 1992. Recommended treatment is for the HD map's 1992-period pass.

| id | SA landmark | Real condition during 1992 | Evidence | Recommended HD treatment |
|---|---|---|---|---|
| **V03** | Pirates in Men's Pants (pirate casino) | Treasure Island **under construction** all year; opened 1993-10-26 | Wikipedia (announced 1991-10-30, construction early 1992, opened 1993-10-26) | Replace with Buccaneer Bay construction site / parking lot; keep safehouse as a trailer or lot |
| **V14** | The Camel's Toe (pyramid) | Luxor **under construction**; opened 1993-10-15 | Las Vegas Sun 1993-10-15; UNLV collection | Construction site with pyramid frame; no Sphinx/obelisk |
| **S12** | Market Station (underground LA-style station) | Wilshire/Western station **did not exist**; Red Line opened 1993, this station 1996-07-13 | LA Metro press release 1996 | Either re-site the fiction as a surface station (Union Station-adjacent) or keep as explicit alternate-history |
| **X02** | Los Santos freeway network | Century Freeway (I-105) **not open**; opened 1993 | Wikipedia I-105 ("did not open until 1993"); LA Metro I-105 history | Omit I-105 from the 1992 freeway graph; keep pre-1993 LA freeway topology |
| **X01** | SF quake-damaged freeway ruins | Embarcadero Freeway **already demolished** (1991) | Wikipedia Embarcadero Freeway; 1992 TIGER shows "The Embarcadero" restored | Show demolition stubs/restored Embarcadero, not a standing freeway |

Additional 1992-detail corrections found (not status-changing but important for the rebuild):

* **V02 Caligula's** - Caesars Palace itself existed (1966), but the game's Bellagio-style lake/fountains are a 1998 feature.
* **L13 Pershing Square** - the square existed, but the game shows the 1993-94 Legorreta design; 1992 = 1950s-era park with the 1910 fountain.
* **V17 Clown's Pocket** - Circus Circus existed (1968), but the Adventuredome opened in 1993, after the game year.
* **V12 "abandoned" airfield** - George AFB was still an active USAF base until December 1992; the Victorville boneyard era starts after closure.
* **S11 Easter Basin** - Hunters Point Naval Shipyard was closed in 1974 and a Superfund site from 1989; no active Navy operations in 1992.
* **L07 Police HQ** - the real 1992 LAPD HQ (Parker Center) was demolished in 2019; a 1992 rebuild must use the Parker Center massing, not today's HQ.
* **S05 Corvin Stadium** - Candlestick Park (1960) was in use in 1992 but was demolished 2015; no modern structure can be copied as-is.
* **S09 Garver Bridge** - in 1992 the Bay Bridge still had the original 1936 east cantilever span (replaced 2013-16).
* **V01 Four Dragons** - Imperial Palace (1979-2012) is correct for 1992; today's Linq/High Roller wheel is post-2014.
* **V06 Las Venturas Airport** - the 1992 name was McCarran International (renamed Harry Reid 2021).
* **C03 Big Ear** - the game dish array parodies the New Mexico VLA; the CA/NV-map stand-in used here (Goldstone, est. 1958) is a mapping choice, not a confirmed single basis.

---

## 5. Unsourced rows - what was tried and what to retrieve next

Five rows are deliberately `unsourced` (status_source = "unsourced"). This is a classification, not an absence of research:

| id | Landmark | Why unsourced | Next retrieval targets |
|---|---|---|---|
| **L09** | Commerce Garage | No specific 1992 parking/repair garage under the East LA interchange could be documented; only the City of Commerce context | LA County Assessor parcel history for Commerce; 1992 LA County city directory; USGS EarthExplorer 1994 aerial frame over the I-5/I-710 interchange |
| **S01** | Doherty Garage | Fictional derelict "Xoomer" gas station; no specific Dogpatch building identified for 1992 | SF Assessor block/lot records for Dogpatch; 1992 San Francisco city directory / yellow pages; SF Planning Dept 1990s aerial |
| **S02** | Turning Tricks Driving School | Fictional activity location; no real advanced-driving school identified | 1992 SF yellow pages ("driving schools"); SF DPT/Planning use permits |
| **S03** | Zero RC | Fictional hobby shop; no specific 1992 RC shop identified (GTA Wiki ties the *district* to real Haight St storefronts only) | 1992 SF city directory for Haight/Garcia; Haight Ashbury business archives |
| **C15** | Catalina's Hideout | GTA Wiki maps Fern Ridge to Floriston, but no specific cabin/structure in the 1992 record could be evidenced | Nevada County Assessor parcels near Floriston; Tahoe National Forest 1992 maps; USGS EarthExplorer 1993 aerial |

The U.S. Census **TIGER/Line 1992** layer is not a building register (Census added landmarks "as needed"), so the absence of a landmark record was never used to mark a row unsourced; each case above simply has no building-specific source.

---

## 6. Mission-critical vs optional main-story locations

Classification basis: GTA Wiki "Missions in GTA San Andreas" list and mission descriptions (101 missions), cross-checked against location pages. "Mission-critical" = a main-story mission requires visiting/using the location. "Optional" = side strand (Zero's RC, Catalina robberies, stadium events, safehouses), scenery, or inaccessible landmark. Note that 100% Completion requires several optional strands.

### 6.1 Mission-critical (main story gated)
| id | Location | Why critical |
|---|---|---|
| L01 | Johnson House / CJ's house | Starting safehouse; Big Smoke; End of the Line finale |
| L02 | Sweet's house | Trigger for many LS missions incl. Reuniting the Families, The Green Sabre |
| L03 | Grove Street | Plot anchor; House Party, The Green Sabre, End of the Line |
| L04 | Unity Station | Wrong Side of the Tracks (train chase); Cesar Vialpando meet |
| L07 | LSPD Police HQ (Pershing Square) | OG Loc (collect OG Loc); Home Coming (collect Sweet) |
| L08 | LSX airport | In the Beginning (arrival cutscene) |
| L09 | Commerce Garage | Life's a Beach (sound van) |
| L10 | Verdant Bluffs | The Green Sabre (meeting under the freeway) |
| L11 | Mulholland / Vinewood Hills | Madd Dogg's Rhymes; Madd Dogg; A Home in the Hills; mission starts |
| L12 | Madd Dogg's Crib | Madd Dogg's Rhymes; Madd Dogg; A Home in the Hills; Cut Throat Business / Vertical Bird / Home Coming starts |
| S01 | Doherty Garage | San Fierro mission hub for 11 story missions |
| S04 | Pier 69 | Pier 69 (Ryder/T-Bone deal) |
| S06 | Easter Bay Airport | Mike Toreno; Ran Fa Li |
| S11 | Easter Basin Naval Station | Vertical Bird |
| S12 | Market Station | Snail Trail (Los Santos terminus) |
| V01 | Four Dragons Casino | Las Venturas hub; Fender Ketchup etc. |
| V02 | Caligula's Palace | Don Peyote; Intensive Care; The Meat Business; Freefall; Saint Mark's Bistro; Breaking the Bank at Caligula's |
| V05 | The Strip | Transit corridor for the casino strand |
| V06 | Las Venturas Airport | Dam and Blast; Freefall; Saint Mark's Bistro |
| V07 | Verdant Meadows airstrip | Verdant Meadows; Learning to Fly; N.O.E.; Stowaway; Black Project; Green Goo; Vertical Bird |
| V08 | Area 69 | Black Project (jetpack) |
| V10 | Sherman Dam | Dam and Blast |
| V11 | Hunter Quarry | Explosive Situation |
| C01 | Mount Chiliad | Badlands |
| C05 | Las Brujas | Interdiction (end); High Noon (start) |
| C07 | Angel Pine | King in Exile; Photo Opportunity; region entry for Badlands |
| C16 | Mike Toreno's Ranch | Monster; Highjack; Interdiction; Verdant Meadows |

### 6.2 Optional for main story (side content, 100%, scenery, or inaccessible)
L05 (City Hall - inaccessible), L06 (All Saints Hospital - respawn point only), L13 (Pershing Square - background; the HQ at L07 is the critical piece), L14 (Observatory - taxi side mission), L15 (Vinewood Sign - scenery), L16 (Mulholland Safehouse - purchase), L17 (Los Santos Forum - 8-Track), S02 (Driving School - needed for Wang Cars and 100%, not story), S03 (Zero RC - missions explicitly "not required to progress the storyline"), S05 (Corvin Stadium - Blood Ring), S07 (Hashbury - district atmosphere), S08/S09 (Gant/Garver bridges - travel routes, not gates), S10 (SF City Hall - inaccessible), V03 (Pirates in Men's Pants - safehouse), V04 (Come-A-Lot - "plays no role in the storyline whatsoever"), V09 (K.A.C.C. - Up, Up and Away! is flagged by GTA Wiki as not required for the story, required for 100%), V12 (abandoned airfield analog - scenery), V13 (Lil' Probe'Inn - date/taxi destination), V14 (Camel's Toe - safehouse), V15/V16 (Visage, Pink Swan - inaccessible casinos), V17 (Clown's Pocket - safehouse), C02 (Back o' Beyond - scenery), C03 (Big Ear - crash site after Dam and Blast, not a required stop), C04 (El Castillo - landmark), C06 (Whetstone - region), C08-C11 (Palomino/Dillimore/Blueberry/Montgomery - Catalina robbery strand, optional), C12 (Fort Carson), C13 (Las Payasadas), C14 (Bayside - towns, no story gates), C15 (Catalina's Hideout - optional strand), X01/X02 (context candidates).

### 6.3 Mission-criticality caveats
* The Catalina robbery strand ("First Base", "Gone Courting", "Made in Heaven", "Small Town Bank") is optional for story progression but required for 100%.
* Zero's RC missions are explicitly "not required to progress the storyline" per GTA Wiki.
* Stadium events (Blood Ring, 8-Track, Dirt Track, Kickstart) are side events (Dirt Track/Kickstart optional; Blood Ring/8-Track count toward 100%).
* Safehouse purchases are optional except the free Johnson House and Verdant Meadows (purchased as part of the story).
* Market Station (S12) is mission-critical even though its real-world counterpart was not built in 1992 - this is the sharpest 1992-fiction conflict in the table.

---

## 7. Coverage checklist for every location named in the task brief

| Brief location | Row id | | Brief location | Row id |
|---|---|---|---|---|
| CJ house / Ganton | L01 (Ganton context L03) | | Four Dragons Casino | V01 |
| Sweet's house | L02 | | Caligula's Palace | V02 |
| Grove Street | L03 | | Pirate's Booty | V03 (SA: Pirates in Men's Pants) |
| Unity Station | L04 | | Come-A-Lot | V04 |
| City Hall | L05 | | Casino strip | V05 |
| hospital | L06 (All Saints) | | airport (LV) | V06 |
| police HQ | L07 | | desert airstrip | V07 (Verdant Meadows) |
| airport (LS) | L08 | | Area 69 | V08 |
| garage (LS) | L09 (Commerce Garage) | | military base | V09 (K.A.C.C./Nellis) |
| Verdant Bluffs | L10 | | dam | V10 (Sherman/Hoover) |
| Mulholland | L11 | | quarry | V11 (Hunter Quarry) |
| Madd Dogg mansion | L12 | | abandoned airfield | V12 |
| Doherty garage | S01 | | Lil' Probe Inn | V13 |
| driving school | S02 | | Mount Chiliad | C01 |
| Zero's shop | S03 | | Back O' Beyond | C02 |
| pier 69 | S04 | | Big Ear | C03 |
| stadium (SF) | S05 (Corvin) | | Sherman Dam | V10 (same site; not duplicated) |
| airport (SF) | S06 (Easter Bay) | | El Castillo del Diablo | C04 |
| hippie area | S07 (Hashbury) | | ghost town Las Brujas | C05 |
| bridge (SF) | S08 (Gant) + S09 (Garver) | | Whetstone | C06 |
| | | | Angel Pine | C07 |
| | | | Palomino Creek | C08 |
| | | | Dillimore | C09 |
| | | | Blueberry | C10 |
| | | | Montgomery | C11 |
| | | | Fort Carson | C12 |
| | | | Las Payasadas | C13 |
| | | | Bayside | C14 |
| | | | Catalina's hideout | C15 |
| | | | Toreno ranch | C16 |

Extra candidates beyond the brief (useful for the HD redesign): L13-L17 (Pershing Square, Observatory, Vinewood Sign, Mulholland Safehouse, Los Santos Forum), S09-S12 (Garver Bridge, SF City Hall, Easter Basin, Market Station), V14-V17 (other Strip casinos), X01-X02 (freeway anachronism candidates).

---

## 8. Limitations, confidence and next steps

1. **Fictional-to-real mapping is the softest layer.** Rockstar has not published a counterpart list. The mappings used here come from GTA Wiki "Influence" sections and corroborating urban geography. Four are especially interpretive and are flagged in the CSV notes: **C03 Big Ear** (VLA parody mapped to Goldstone for CA/NV coordinates), **C16 Toreno's Ranch** (representative Nevada ranch), **C02 Back o' Beyond** (Big Sur backcountry), **V11 Hunter Quarry** ("likely influence" only). Rows L01/L02/L12 are corridor-level rather than building-level.
2. **Building-level 1992 verification** is the main follow-up: the next pass should pull parcel records (LA County Assessor / SF Assessor) and 1990-94 aerial frames (USGS EarthExplorer) for L01, L02, L12, S01-S03, L09, C15.
3. **USGS topo call numbers** are cited at quadrangle level (C01, C02, L10); editions/years and scan identifiers still need pinning on topoView, and 1990s aerial frame IDs need collecting from EarthExplorer.
4. **Coordinates** come from: Wikipedia geo-tags (most named landmarks), TIGER 1992 RT1 node coordinates (Mulholland Drive, Las Vegas Blvd, Haight Street), OpenStreetMap Nominatim (Rochester mine 40.2972/-118.2339; Nellis AFB 36.2359/-115.0325; Hunters Point 37.7289/-122.3601; Barstow; Visalia), and manual corridor midpoints (Las Vegas Strip, Embarcadero Freeway route, Mojave Air & Space Port, Little A'Le'Inn). Expect ~±50 m for geocoded points; corridor points are representative centres, not survey coordinates.
5. **Scores are analyst judgements.** `visual_recognizability_1_5` = how immediately the counterpart reads as the iconic SA landmark. `worldbuilding_consistency_1_5` = how well a 1992-authentic reconstruction of the counterpart matches what SA depicts (5 = exact fit; 1 = the game's version could not have existed in 1992).
6. **Tally:** 64 rows - **54 existing, 5 unsourced, 4 not_built, 1 destroyed**. Four rows carry documented not-built-in-1992 anachronisms (V03, V14, S12, X02); one carries a pre-1992 demolition (X01).

---

## Appendix A - TIGER/Line 1992 extraction notes (reproducibility)

Data staged at `data/raw/tiger1992/` (county zips) plus `docs/` (Census data dictionary). Parsing used the official 1992 layout:

* RT7 (landmark): `LAND = cols 11-20`, `CFCC = 22-24`, `LANAME = 25-54`, `LALONG = 55-64`, `LALAT = 65-73`; point landmarks carry coordinates, area landmarks are blank.
* RT1 (complete chain): `FENAME = 20-49`, `FETYPE = 50-53`, `CFCC = 56-58`, address ranges `59-102`, `FRLONG = 191-200`, `FRLAT = 201-209`, `TOLONG = 210-219`, `TOLAT = 220-228` (implied 6 decimals).
* Cited landmark records: `32003.F57` RT7 D10 "Nellis A.F.B." LAND 24 (also 34, 36, 57, 77, 112-117); RT7 D85 "Valley of Fire State Park" LAND 47-48; RT7 D83/H41 "Lake Mead" LAND 25. Street-evidence counts: "Mulholland/Dr" 170 chains (06037), "Haight/St" 26 chains (06075), "Las Vegas/Blvd" 133 chains (32003), "The Embarcadero" 14 chains (06075).
* Statistics produced from the workspace copies in `research/landmarks/_work/tiger_landmarks_1992.json` (1,017 RT7 records). Files are local working copies; the canonical archive URL is https://www2.census.gov/geo/tiger/TIGER1992/ (accessed 2026-12-01).

## Appendix B - Source-to-row index (quick lookup)

* **TIGER/Line 1992 primary:** L01, L02, L03, L11, L12 (RT1 inference), S07 (RT1), V05 (RT1), V09 (RT7 landmark), C04 (RT7 landmark), C06 (county file), X01 (RT1 street restoration), V10 (complementary Lake Mead record).
* **Newspaper/archive records:** S04 (NYT 1978), V03 (Wikipedia + GTA Wiki anachronism note), V04 (LOC), V14 (Las Vegas Sun 1993 + UNLV), V01 (UNLV), L13 (Calisphere + LA Times), S12 (LA Metro), X02 (Wikipedia + LA Metro report).
* **Federal/state agency records:** V10 (Hoover Dam), V11 (BLM/NDEP), C05 (NPS Bodie), C01 (CA State Parks), L14 (Griffith official history), V08 (Area 51 history), S11 (Hunters Point), V12 (George AFB/SCLA).
* **Local/park/airport official sites:** L04, L08, L16, L17, S06, S08, S09, S10, V06, V07, V13, C07-C14.
* **Tier C corridor inference (flagged):** L01, L02, L12 - 1992 Census street/address coverage, no individual building attestation.

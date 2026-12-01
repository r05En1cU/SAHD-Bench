# San Andreas HD - Place-Name Research and HD Naming System

Deliverable B for task-2 (lore/naming research). Prepared 2026-12-01 UTC by lorekeeper.
Companion data: research/naming/sa_places.csv - 168 rows, 8 columns (sa_name, place_type, region, real_counterpart, first_appearance, hd_treatment, proposed_hd_name, rationale).

## 0. What "HD" means here (read first)

This is a naming system for a modern HD-era rebuild of the GTA San Andreas map (1992 setting), not a replacement for GTA V's Los Santos.

- **Policy P (remake policy).** The 3D Universe names are the canonical map labels. The HD Universe (GTA IV, GTA V, GTA Online) is used as (a) canon evidence for names Rockstar has already carried forward and (b) style precedent. We do **not** import GTA V's replacement district names (Davis, Strawberry, Del Perro, Rockford Hills, Vespucci, etc.) onto the 3D districts, because this project is a rebuild of the 1992 SA map, not a re-cast of GTA V.
- **HD-attested names are protected (R8):** San Andreas, Los Santos, San Fierro, Las Venturas, Los Santos County, Grove Street, Vinewood, Mount Chiliad, Red County, Flint County, Bone County. GTA Wiki records HD-universe mentions (and, for some, on-screen appearances) for each of these. Whetstone and Tierra Robada are not attested in HD, so any cosmetic change there is low-risk.
- **Blaine County.** GTA V's HD-universe county occupies part of the same northern rural space as our Red/Flint/Bone counties. HD decision: keep the 3D five-county set (the story needs them), and treat Blaine County as a codex-only neighbour or alias it onto the northern edge of Bone County. Do not print two county labels over the same ground. Flagged as a Lead decision in section 11.
- **first_appearance column.** Records the first franchise appearance of the name/place. Most SA map labels debut in GTA San Andreas (2004); San Andreas itself debuts in GTA 1 (1997); some brands/media debut earlier (Ammu-Nation and Pay 'n' Spray in GTA III 2001; Burger Shot, The Well Stacked Pizza Co. and 24/7 in GTA Vice City 2002; Wang Cars in GTA 2 1999). HD-universe reappearances are noted in rationales, not in the column, so the column keeps its "debut" meaning.

## 1. Sources, confidence and limits

- **Primary lore source:** GTA Wiki (Fandom) location/counterpart articles, retrieved 2026-12-01. GTA Wiki is fan-maintained: counterpart attributions are research hypotheses, not Rockstar-official canon. Where GTA Wiki documents an "Influence" section, the CSV cites it; where a counterpart is inferred from the name or geography, the CSV marks "likely" or "not documented".
- **Real-world geography:** Wikipedia articles for the counterpart places (Los Angeles, San Francisco, Las Vegas/Paradise, Orange County, Central Valley, Big Sur/Monterey County, San Mateo County, Hoover Dam, Lake Mead, Area 51, Rachel NV, Bodie CA, Bridgeport CA, Sausalito/Tiburon, Foster City, the Hollywood Sign, etc.).
- **Name inventory:** the 168 zone names exposed by the SA game data (SAMP map-zones include, kristoisberg/samp-map-zones on GitHub) were used as an inventory check for label coverage; the CSV is a curated label set for the HD map, not a 1:1 dump of every zone, but every story-relevant zone and every city/county/feature type is represented.
- **Workspace evidence for the real-geography overlay:** data/raw/tiger1992 contains TIGER/Line 1992 county files for 06075 San Francisco, 06001 Alameda, 06013 Contra Costa, 06081 San Mateo, 06085 Santa Clara, 06041 Marin, 06037 Los Angeles, 06059 Orange and 32003 Clark (Nevada). data/raw/dem contains N34W118, N34W117, N34W119 (Los Angeles basin), N37W122, N37W123, N38W122, N36W122 (San Francisco Bay / Monterey) and N36W116 (Las Vegas Valley). These confirm the three-metro + Central Coast + Mojave/Nevada geography the naming table assumes.
- **Confidence grades** used in section 10 and in CSV wording: A = documented counterpart (GTA Wiki "Influence" section or unambiguous name calque); B = inferred from name/geography; C = no counterpart documented (generic or invented for HD).
- This note decides labels and the rules for choosing them. It does not decide geometry or polygon assignment.

## 2. Taxonomy: what counts as what (and the Badlands trap)

The 3D state canon is fixed. GTA Wiki, State of San Andreas (3D Universe): "The state is divided into three cities and five counties: the cities of Los Santos, San Fierro and Las Venturas; and the counties of Red County, Flint County, Whetstone, Tierra Robada and Bone County."

| Category | Examples in SA | Map-label tier | Notes |
|---|---|---|---|
| state | San Andreas | 1 | one label |
| city | Los Santos, San Fierro, Las Venturas | 1 | exactly three |
| county | Red County, Flint County, Whetstone, Tierra Robada, Bone County | 1 | "County" suffix only for Red/Flint/Bone; Whetstone and Tierra Robada are counties even without the word (Whetstone is called "Whetstone County" in-game) |
| district / neighbourhood | Ganton, Vinewood, Doherty, Redsands East | 2 | biggest label class (36 plain district rows plus compound district types) |
| rural town / settlement | Blueberry, Angel Pine, Fort Carson, Bayside | 2 | ten 3D rural towns (incl. Fort Carson, the Bone County seat) |
| terrain region | Back o' Beyond, Flint Range, The Badlands | 3 | landscape description, never administration |
| water body | San Fierro Bay, Sherman Reservoir, Fisher's Lagoon | 3 | |
| road | Los Santos Freeway, Julius Thruway, The Strip | 2-3 | |
| bridge | Gant, Garver, Kincaid; the four Sound bridges | 3 | |
| landmark | Mount Chiliad, Vinewood Sign, Sherman Dam, The Big Ear | 2-3 | |
| institution | airports, rail stations, casinos, military base, stadiums | 3 | in-world signage is the label |
| brand / media | Ammu-Nation, WCTR, K-DST, Cluckin' Bell | signage | not geography |

**The Badlands trap.** "Badlands" is **not** a county and not an official region in GTA San Andreas. In the 3D universe it is the title of a mission (C.R.A.S.H. send CJ to kill a witness on Mount Chiliad) and, in fan usage, a loose name for the desert/countryside between Los Santos and Las Venturas. The 168 in-game zone names contain no "Badlands" zone. HD decision: keep **The Badlands** only as a tier-3 scenic label for the transition countryside, never print it as a county equivalent, and keep the county labels Red/Flint/Bone. This is the most common lore error in SA map redesigns and should be enforced by the map legend.

## 3. The HD naming system

### 3.1 Name layers

- **L1 Spanish land-grant / colonial layer.** Los Santos, San Fierro, Las Venturas, Tierra Robada, Las Barrancas, El Castillo del Diablo, El Corona, Las Flores, Aldea Malvada. This layer belongs to the southern basin, the coast, and the Robada/desert fringe, and should be grammatical Spanish (see R3a). It carries the fiction that the state was carved from mission land grants before the Anglo mining/rail boom.
- **L2 Anglo rural layer.** Blueberry, Dillimore, Montgomery, Palomino Creek, Fern Ridge, Angel Pine, Bayside, Fort Carson. Names follow real California rural patterns: colour/fruit, plant, landform, or surname. No county-scale joke names (R6 sub-rule).
- **L3 Industrial / transport / state layer.** Julius Thruway, Harry Gold Parkway, Sobell Rail Yards, Cranberry Station, Linden Station, Yellow Bell Station, K.A.C.C. Military Fuels, Easter Bay Airport, Ocean Docks, Brown Streak Railroad, LVA Freight Depot. This layer is deliberately Cold War-flavoured in Las Venturas (the thruway is named after Julius Rosenberg, the parkway after Harry Gold, the rail yards after Morton Sobell - see GTA Wiki trivia).
- **L4 Media / brand / institution layer.** Ammu-Nation, Cluckin' Bell, Burger Shot, The Well Stacked Pizza Co., 24/7, Pay 'n' Spray, Wang Cars, Zero's RC, Juank Air, WCTR, K-DST, K-Rose, Radio Los Santos, Playback FM, SF-UR, Radio X, CSR 103.9, Bounce FM, K-JAH West, Master Sounds 98.3, and the casino brands. HD universe precedent: GTA V reuses many of these (Ammu-Nation, Cluckin' Bell, Sprunk-line brands, etc.), so the layer is canon-safe.
- **L5 Indigenous terrain layer (new in HD).** GTA V already uses real California ethnonyms for terrain (Tongva Hills, Tataviam Mountains, Chumash). The 3D SA map used almost no indigenous toponyms, which is the biggest cultural-geography gap for a California-based setting. Recommendation: add 4-5 names at **terrain tier only**, using an attested ethnonym plus an English landform (e.g. Tongva Hills for the hills west of Los Santos, Tataviam Range for the northern Los Angeles ranges, Chumash Coast for the Central Coast stretch, Yokuts Valley for the Central Valley floor). Do not invent pseudo-indigenous words and do not rename any story-critical label to an indigenous name. These are optional additions, not CSV rewrites.

### 3.2 Rules R1-R8

**R1 - Story-anchor immutability.** A name that the main story cannot be told without is immutable. This covers the three cities, Grove Street, the five counties, Mount Chiliad, Angel Pine, Doherty/Doherty Garage, Area 69, Verdant Meadows, Sherman Dam, Toreno's Ranch, The Farm, Caligula's Palace, The Four Dragons Casino and The Strip.

**R2 - Diegetic-institution retention.** In-world institutions, brands and media keep their spelling, because their sign is the label: Ammu-Nation, Cluckin' Bell, Burger Shot, The Well Stacked Pizza Co., 24/7, Pay 'n' Spray, Wang Cars, Zero's RC, Juank Air, Brown Streak Railroad, Zombotech, all 12 radio stations, all casino brands, airports and rail stations. This is also the layer HD universe reuse protects (R8).

**R3 - Language-register rules.**
- **R3a Spanish layer:** grammatical Spanish only, concentrated in the south/coast and the Robada/desert fringe. Corrections are allowed and expected where the 3D name is wrong: Los Flores -> Las Flores, El Quebrados -> Los Quebrados, Valle Ocultado -> Valle Oculto. A grammatically wrong name wastes the authenticity budget in a setting whose whole Spanish layer is a joke on California's mission-era toponyms.
- **R3b Anglo rural layer:** plausible California/Nevada rural toponyms (colour, plant, landform, surname). Joke names are allowed for roadside businesses (Las Payasadas' Big Pecker sign) but not for county-scale administrative labels.
- **R3c limited real-name exception:** SA already carries a handful of genuine real names unchanged - Pershing Square, Chinatown, Mulholland (Drive), Rodeo (Drive echo), the Hollywood-sign analogue. Keep that set small (about ten names statewide) rather than expanding it; it reads as deliberate, not as a copy.
- **R3d indigenous terrain layer:** see L5. Terrain tier only, real ethnonyms, GTA V precedent.

**R4 - Label-class grammar and no-duplicate-stem rule.**
- Grade-separated freeway junction = **Interchange**; rural highway junction = **Junction**; named city street corner = **Intersection**. Hence Mulholland Intersection -> Mulholland Interchange, Pilson Intersection -> Pilson Interchange, Blackfield Intersection -> Blackfield Interchange, but Montgomery Intersection -> Montgomery Junction, Flint Intersection -> Flint Junction, Robada Intersection -> Robada Junction.
- No two labels in the same view may share an undifferentiated toponym stem. Juniper Hill and Juniper Hollow collide -> rename one (Laurel Hill). Verdant Bluffs and Verdant Meadows collide -> rename the non-story one (Fern Dell). Mulholland and Mulholland Intersection double-label -> the intersection becomes an Interchange. Blackfield appears as district, intersection, chapel and stadium -> suffix the features and reclass the junction.
- Legitimate name families are allowed when the suffix distinguishes the feature (Flint County / Flint Range / Flint Water; Sherman Dam / Sherman Reservoir; Easter Basin / Easter Bay Airport / Easter Tunnel), because that is exactly how real US counties name their features (Kern County / Kern River / Kernville).

**R5 - Merge and composite rule.** Merge labels when (a) several labels name one feature (the four Julius Thruway arms; Blueberry Acres and Blueberry; Bayside Marina and Bayside; the four San Andreas Sound bridges), or (b) a sub-feature label merely repeats its parent at map scale. Split a composite label only if the HD map's scale keeps both real places legible (Willowfield = Wilmington + Willowbrook; El Corona = Lennox + Pico-Union; Angel Pine = Big Sur + Lone Pine). Otherwise keep one composite label and document the composite.

**R6 - Tone and label budget.** Map-label character budgets: tier 1 <= 18 characters, tier 2 <= 22, tier 3 <= 28. No juvenile label where a standard feature name works (Hanky Panky Point -> Inspiration Point; Cock Rock -> no label; Windy Windy Windy Windy Street -> Corkscrew Street). The joke survives in-world (signage, radio, dialogue), not in the map legend. Delete labels for minor features with no story or set-piece function (Hilltop Farm, Hampton Barns, North Rock).

**R7 - 1992 period plausibility.** A 1992-set map cannot show post-1992 names. Concrete flags: Las Venturas Airport must carry its 1992 identity (real McCarran-era, not the 2021 Harry Reid rename); the Camel's Toe (Luxor, opened 1993), Pirates in Men's Pants (Treasure Island, opened 1993) and V-Rock Hotel (Hard Rock, opened 1995) are anachronistic in SA itself and need either a 1992 construction-site/soft-launch treatment in the HD world or an accepted one-to-two-year fudge. No post-1992 brand names in signage.

**R8 - HD-continuity precedence.** If a name is attested in the HD universe, treat it as protected and prefer the HD spelling where there is a conflict. HD-attested: San Andreas, Los Santos, San Fierro, Las Venturas, Los Santos County, Grove Street, Vinewood, Mount Chiliad, Red County, Flint County, Bone County. This is the reason the CSV keeps those names without further debate.

### 3.3 Decision tree (apply in order)

1. Story anchor (R1)? -> **keep**.
2. In-world institution, brand or medium (R2)? -> **keep its spelling**.
3. Attested in the HD Universe (R8)? -> **keep**.
4. Fails a register test (R3) - grammar error, layer mixing, period-inaccurate name? -> **rename**.
5. Duplicates another label or names one feature twice (R4/R5)? -> **merge or rename one**.
6. Minor feature with no story or set-piece function (R6)? -> **delete the label** (the feature stays in world).
7. Otherwise -> **keep** and assign a label tier.

This tree reproduces every decision in the CSV: see the rename log (section 7) and the merge/delete log (section 8).

## 4. Treatment summary

| hd_treatment | count | share (approx) | meaning |
|---|---|---|---|
| keep | 137 | ~82% | label retained verbatim (R1, R2, R8, or passes all tests) |
| rename | 18 | ~11% | same feature, corrected/replaced label (R3/R4/R6/R7) |
| merge | 7 | ~4% | several SA labels collapse into one HD label (R5) |
| delete | 6 | ~4% | label removed from the HD map (feature may remain unnamed) |
| **total** | **168** | 100% | |

No story-required location is deleted. The six deletes are one artifact label (San Andreas County), one act-gate water body (San Andreas Sound), and four minor non-story features (Hilltop Farm, Hampton Barns, North Rock, Cock Rock). The 18 renames are toponymic/label-class changes; the only rename that touches a mission set-piece label is Mulholland Intersection -> Mulholland Interchange, and mission dialogue may keep the colloquial "intersection" while the map legend prints Interchange.

## 5. Required mapping: SA -> real -> HD (three cities and five rural counties)

| Level | SA name | Real counterpart(s) (confidence) | HD name | HD label tier | HD county / seat and notes |
|---|---|---|---|---|---|
| state | San Andreas | California + Nevada, with Arizona-influenced desert and forest (A) | San Andreas | 1 | state; HD-universe canon (GTA V) |
| city | Los Santos | Los Angeles / Los Angeles County (A) | Los Santos | 1 | HD county: Los Santos County (HD-universe canon, based on LA County); county seat Los Santos |
| city | San Fierro | San Francisco, consolidated city-county (A) | San Fierro | 1 | HD "City and County of San Fierro" (SF is a consolidated city-county); county seat San Fierro |
| city | Las Venturas | Las Vegas + Paradise, Clark County NV (A) | Las Venturas | 1 | HD county: Venturas County (new, mirrors Clark County); county seat Las Venturas. Alternative: leave the city unlabelled by county as in 3D, but a county-tier label is needed for a modern map legend |
| county | Red County | Orange County (name pun) + Central Valley + San Fernando Valley (A) | Red County | 1 | seat Dillimore (the only police station in the county, i.e. county sheriff hub); largest town Palomino Creek (Bakersfield analogue) |
| county | Flint County | Central Coast California incl. Gaviota Tunnel + Yosemite/Kings Canyon interior + Santa Cruz Mountains (A) | Flint County | 1 | no incorporated town; county services at Flint Junction (renamed from Flint Intersection) |
| county | Whetstone | Big Sur / Monterey County + San Mateo County geography (A) | Whetstone (County) | 1 | seat Angel Pine (only settlement); Mount Chiliad in west Whetstone |
| county | Tierra Robada | Sierra Nevada (name pun) + Marin County west end + Great Basin east end (A) | Tierra Robada | 1 | seat Los Quebrados (renamed from El Quebrados; sheriff + medical centre); Bridgeport CA model |
| county | Bone County | Nye / Lincoln (GTA Wiki also lists Esmeralda / Mineral) counties NV; Mojave/Colorado Plateau landforms (A) | Bone County | 1 | seat Fort Carson (GTA Wiki states Fort Carson is the county seat); includes Area 69, Verdant Meadows, Sherman Dam corridor |
| HD addition | Los Santos County | Los Angeles County (A) | Los Santos County | 1 | HD-universe canon (GTA V); needed to give Los Santos a county-tier label. Do not print "San Andreas County" (3D artifact, deleted). |
| HD addition | Venturas County | Clark County, Nevada (B) | Venturas County | 1 | new in HD to mirror Clark County; needed because 3D Las Venturas has no county label. Seat Las Venturas. |
| HD reference only | Blaine County (GTA V) | San Bernardino / Inyo-style southern desert counties (B) | not printed over our map | - | Lead decision: keep 3D five-county set; mention Blaine only in codex, or alias it to the northern Bone County edge |

County geometry mapping for the real-data build: the workspace TIGER 1992 files already cover the real counties this fiction sits on (06075, 06001, 06013, 06081, 06085, 06041, 06037, 06059, 32003). The mapping above is the bridge between those real polygons and the fictional labels: Los Santos -> 06037; San Fierro -> 06075; Red County -> 06059 + Central Valley counties; Flint County -> Central Coast counties + interior; Whetstone -> Monterey/San Mateo; Tierra Robada -> Sierra/Mono/Alpine/Nevada counties + 06041; Bone County -> 32003 + Nye/Lincoln equivalents; Las Venturas -> Clark County 32003.

## 6. Main-story flow support (hard requirement)

GTA Wiki groups the 101 storyline missions into six blocks: Los Santos (29 including the intro), Countryside (Red County, Flint County, Whetstone), San Fierro, Desert (Tierra Robada, Bone County), Las Venturas, Return to Los Santos. That is exactly the flow this HD world must still support.

| Act | Region(s) | HD labels that must exist on the map | SA labels renamed in HD (cosmetic only) | Flow risk |
|---|---|---|---|---|
| 1 | Los Santos | Grove Street, Ganton, Jefferson, Idlewood, Temple, Vinewood/Vinewood Sign, Rodeo, Mulholland, Mulholland Interchange, Verona Beach, Santa Maria Beach, Ocean Docks, Unity Station, Los Santos International Airport, Downtown Los Santos, Civic Center, Pershing Square, Fern Dell | Mulholland Intersection -> Mulholland Interchange; Commerce -> Civic Center; Verdant Bluffs -> Fern Dell; Los Flores -> Las Flores; Conference Center -> Convention Center | none: all mission locations keep a label; dialogue can still say "Mulholland Intersection" |
| 2 | Red County, Flint County, Whetstone | Dillimore, Fern Ridge, Blueberry, Montgomery, Palomino Creek, Angel Pine, Mount Chiliad, Shady Cabin, Shady Creeks, The Farm, Back o' Beyond, Flint Junction, Montgomery Junction, Inspiration Point | Blueberry Acres -> Blueberry (merge); Hanky Panky Point -> Inspiration Point; Montgomery/Flint Intersection -> Junction | none: mission-location towns keep their names; only sub-labels are merged/corrected |
| 3 | San Fierro | Doherty, Doherty Garage, Cranberry Station, Hashbury, Battery Point, Pier 69, Gant Bridge, Garver Bridge, Kincaid Bridge, Easter Bay Airport, Easter Basin, Downtown San Fierro, Union Plaza, Corkscrew Street, Missionary Hill, Queens, Calton Heights, Paradiso | Windy Windy Windy Windy Street -> Corkscrew Street; Downtown Square -> Union Plaza; Juniper Hill -> Laurel Hill | none: 'Pier 69', 'Ice Cold Killa' (Jizzy's Pleasure Domes at Battery Point) and 'Yay Ka-Boom-Boom' (crack lab in Doherty) all keep their locations |
| 4 | Tierra Robada, Bone County | Toreno's Ranch, Sherman Dam, Sherman Reservoir, Verdant Meadows, Area 69, Lil' Probe Inn, The Big Ear, Regular Tom, Fort Carson, Las Payasadas, Las Brujas, Hunter Quarry, Calico Junction (new label for the unnamed east-Bone town), Los Quebrados | El Quebrados -> Los Quebrados; Valle Ocultado -> Valle Oculto; East Bone County Town -> Calico Junction; Cock Rock label deleted | none: every Act 4 mission site ('Monster', 'Highjack', 'Interdiction', 'Verdant Meadows', 'Learning to Fly', 'N.O.E.', 'Stowaway', 'Black Project', 'Green Goo') keeps a label |
| 5 | Las Venturas | The Strip, Old Venturas Strip, Caligula's Palace, The Four Dragons Casino, The Camel's Toe, The Clown's Pocket, Come-A-Lot, The Visage, V-Rock Hotel, Las Venturas Airport, Julius Thruway, Harry Gold Parkway, Pilson Interchange, Blackfield Interchange | Pilson/Blackfield Intersection -> Interchange; Julius Thruway segments -> one label (merge) | none: the heist locations and the Strip keep their names |
| 6 | Los Santos | Grove Street, Ganton, Mulholland, Verona Beach, Los Santos International Airport, Ocean Docks | none | none: 'Home Coming' and 'End of the Line' are anchored on Grove Street |

**Topology must be preserved, not just names.** HD must keep Los Santos in the south-east, San Fierro in the north-west, Las Venturas in the north-east, Red County between Los Santos and the interior, Flint County and Whetstone to the south-west, and Tierra Robada and Bone County to the north/north-east. The real California/Nevada geometry expands distances (the 3D state is about 33 km2 compressed; the real metros are hundreds of km apart) but the order of travel and the act gates must survive. If a rebuilt real-geometry map moves a city, the naming system still works; if it reorders the acts, the story does not.

**Act-gate note.** The 3D game uses San Andreas Sound (a water body between Red County and Las Venturas) plus an instant 4-star wanted level as the Act 2/5 barrier, and the San Fierro act as the trigger for Las Venturas access. Real CA/NV geography has no such water: HD must gate the same flow with the Colorado River / Lake Mead crossing at the Sherman Dam corridor, the Verdant Meadows airstrip unlock after Act 3/4, and wanted-level logic. This is why the CSV retires San Andreas Sound and merges its four bridges into one Colorado Crossing.

**Guard list - never rename in a later pass:** Los Santos, Grove Street, San Fierro, Las Venturas, Red County, Flint County, Whetstone, Tierra Robada, Bone County, Mount Chiliad, Angel Pine, Doherty, Doherty Garage, Caligula's Palace, The Four Dragons Casino, The Strip, Area 69, Verdant Meadows, Sherman Dam, Toreno's Ranch. Every one is "keep" in the CSV.

## 7. Rename log (18 entries)

All renames keep the underlying feature and its story function; only the label text changes.

| SA name | HD name | Reason code | Detail / story impact |
|---|---|---|---|
| Mulholland Intersection | Mulholland Interchange | R4 label class | Grade-separated freeway junction; site of the 'Green Sabre' shoot-out. Mission dialogue may keep the colloquial "intersection"; the map legend prints Interchange. |
| Commerce | Civic Center | Clarity (R4/R5) | 'Commerce' is a real separate LA County city and mislocates the DTLA civic cluster; 'Civic Center' matches City Hall + Convention Center. No mission uses the label. |
| Conference Center | Convention Center | R4 standardisation | US usage is 'Convention Center'; removes ambiguity with conference venues and matches the real convention-centre model. No story impact. |
| Verdant Bluffs | Fern Dell | R4 duplicate stem | Frees the 'Verdant' stem for the story-critical Verdant Meadows; 'Fern Dell' is a real Griffith Park feature in the correct park register. No story impact. |
| Los Flores | Las Flores | R3a Spanish grammar | 'Flores' is feminine; 'Las Flores' is correct. The correction is consistent with the city's Spanish layer. No story impact. |
| Juniper Hill | Laurel Hill | R4 duplicate stem | Two 'Juniper' districts in one city confuse scanning; 'Laurel Hill' follows San Francisco's tree/hill naming (Laurel Heights). No story impact. |
| Windy Windy Windy Windy Street | Corkscrew Street | R6 label budget | Four-word repetition is a joke that cannot fit a map label; 'Corkscrew' keeps the Lombard Street reference. No story impact. |
| Downtown Square | Union Plaza | R4 duplicate stem | 'Downtown' already labels the district; the square gets its own parody of Union Square. No story impact. |
| El Quebrados | Los Quebrados | R3a Spanish grammar | GTA Wiki flags the name as misspelled Spanish ('El' singular + '-os' plural). 'Los Quebrados' = "the broken ones", matching the derelict mining town. No story impact. |
| Valle Ocultado | Valle Oculto | R3a Spanish grammar | 'Ocultado' is an awkward participle form; 'Valle Oculto' ("hidden valley") is conventional Spanish. No story impact. |
| Whetstone-Flint County Creek | Whetstone Creek | R6 label budget | Two-county official hydronym cannot fit a tier-3 label; both county names remain separate labels. No story impact. |
| Hanky Panky Point | Inspiration Point | R6 tone | Keeps the make-out-overlook function but uses the standard park-overlook name found in real parks. No story impact. |
| Montgomery Intersection | Montgomery Junction | R4 label class | Rural highway junction, not a grade-separated interchange; the town keeps its name. No story impact. |
| Flint Intersection | Flint Junction | R4 label class | Rural highway junction + trailer park; the Flint name family survives. No story impact. |
| Robada Intersection | Robada Junction | R4 label class | Rural highway junction near the dam; keeps the 'Robada' stem for the Tierra Robada story geography. No story impact. |
| Pilson Intersection | Pilson Interchange | R4 label class | Grade-separated US-95-style junction on the Julius Thruway; 'Pilson' survives. No story impact. |
| Blackfield Intersection | Blackfield Interchange | R4 label class | Grade-separated CC-215/I-15-style junction; also stops 'Blackfield' printing three different ways. No story impact. |
| East Bone County Town (unnamed) | Calico Junction | R5 added label | The unnamed settlement between Las Venturas and the desert needs a label; the invented name follows the real Calico Basin/Blue Diamond cluster. Required for Act 4/5 travel legibility. |

## 8. Merge and delete log

### Merges (7)

| SA labels | HD label | Rule | Why / impact |
|---|---|---|---|
| Julius Thruway North, South, East, West | Julius Thruway (single label; directions as sub-labels) | R5 | One beltway, four zone names. The Cold War-spy naming layer is preserved in the single name. No story impact. |
| Blueberry Acres + Blueberry | Blueberry | R5/R6 | The farm is the town's namesake and a second label adds clutter; field geometry carries the meaning. No story impact. |
| Bayside Marina + Bayside | Bayside | R5/R6 | The marina is the town's harbour; render the docks as geometry with an icon. No story impact. |
| The Mako Span, Fallow Bridge, Martin Bridge | Colorado Crossing | R5 | Three highway bridges over the San Andreas Sound, a water body the HD real-geography map deletes. One named crossing replaces them on the Colorado River / Lake Mead corridor. Story gating handled separately (section 6). |
| Frederick Bridge | Brown Streak Railroad crossing (unnamed) | R5 | Rail span over the same deleted water body; the railroad stays, the bridge label disappears. No story impact. |

### Deletes (6)

| SA label | Type | Why / impact |
|---|---|---|
| San Andreas County | county artifact | Contradicts 3D canon (state + five counties); the decal text survives only as a fire-engine Easter egg. No story impact. |
| San Andreas Sound | water body | Artificial gameplay gate with no real CA/NV equivalent; replaced by the Colorado River/Lake Mead corridor + wanted-level gating. This is the one delete with a design consequence (section 6, section 11). |
| Hilltop Farm | farm | Non-story farm label; fields remain in world. No story impact. |
| Hampton Barns | landmark | Non-story barns; no label. No story impact. |
| North Rock | terrain | Non-story outcrop; no label. No story impact. |
| Cock Rock | landmark | The joke survives in world as a photo spot; an HD map legend does not need the label. No story impact. |

## 9. Label tiers and style guide

**Tier budgets**

| Tier | Content | Max chars | Examples |
|---|---|---|---|
| 1 | state, cities, counties, major regions | 18 | San Andreas, Los Santos, San Fierro, Las Venturas, Red County, Bone County, Tierra Robada |
| 2 | districts, rural towns, major landmarks | 22 | Ganton, Vinewood, Doherty, Blueberry, Palomino Creek, The Strip, Old Venturas Strip, Mount Chiliad |
| 3 | features, minor landmarks, institutions, water, bridges | 28 | Sherman Reservoir, The Panopticon, Calico Junction, Easter Bay Airport, Colorado Crossing |

**Conventions**

- **County suffix:** print "Red County", "Flint County", "Bone County" at all zooms; "Whetstone" and "Tierra Robada" may print without "County" at overview zoom (their county status is implied by the tier) but must use "Whetstone County" / "Tierra Robada County" in the full legend.
- **Articles:** keep the article where it is part of the landmark's name (The Strip, The Panopticon, The Farm, The Big Ear, The Visage, The Clown's Pocket). Do not add "The" to names that did not have it.
- **Junction grammar:** Interchange = grade-separated freeway junction; Junction = rural highway junction; Intersection = named city street corner. Never mix these.
- **Road grammar:** Freeway, Parkway, Thruway, Bypass, Highway as separate official suffixes; do not use "Freeway" for the Beltway-style Julius Thruway.
- **Airports:** full name in the legend, short code-style label on the map ("LS Intl. Airport", "Easter Bay Airport", "Las Venturas Airport").
- **Brand punctuation:** preserve in-world punctuation and numerals: Cluckin' Bell, Pay 'n' Spray, Lil' Probe Inn, 24/7, CSR 103.9, K-DST, K-JAH West, Area 69, Pier 69, The Well Stacked Pizza Co.
- **Possessives:** map typography may drop apostrophes ("Fishers Lagoon", "Baysides"? no) while in-world signage keeps them ("Fisher's Lagoon"). Pick one per feature and use it consistently in both places.
- **No duplicate stems in one view:** Juniper (only Juniper Hollow survives), Verdant (only Verdant Meadows survives), Mulholland (district + Interchange suffix is acceptable), Blackfield (district + Chapel/Stadium/Interchange suffixes are acceptable).
- **Approved name families** (suffix distinguishes the feature): Flint (County/Range/Water), Easter (Basin/Bay Airport/Tunnel), Sherman (Dam/Reservoir), Shady (Cabin/Creeks), Rockshore (East/West), Redsands (East/West).
- **Bilingual placement:** Spanish labels belong to the Los Santos basin, the coast and the Robada/desert fringe; do not sprinkle new Spanish names into the Anglo northern counties (existing LS names such as El Corona and Las Flores are correct because they are in the southern basin).
- **US English:** Center, not Centre; Harbor, not Harbour; program not programme.

## 10. Evidence appendices

### A. first_appearance distribution (CSV)

| Debut | Rows | Examples |
|---|---|---|
| GTA 1 (1997) | 1 | San Andreas |
| GTA 2 (1999) | 1 | Wang Cars |
| GTA III (2001) | 2 | Ammu-Nation, Pay 'n' Spray |
| GTA Vice City (2002) | 3 | Burger Shot, The Well Stacked Pizza Co., 24/7 |
| GTA San Andreas (2004) | 160 | every SA map label and all SA-era brands/media |
| GTA San Andreas (2004) - mission title only | 1 | Badlands |
| **total** | **168** | |

### B. HD-universe attestation (R8 evidence)

| Name | HD status (GTA Wiki) | Consequence |
|---|---|---|
| San Andreas | state appears in GTA V | protected |
| Los Santos | city appears in GTA V | protected |
| Los Santos County | county appears in GTA V | protected; used as the LA-county-tier label |
| Grove Street | street named in GTA V dialogue/location | protected |
| Vinewood | district in GTA V | protected |
| Mount Chiliad | mountain in GTA V | protected |
| San Fierro | city mentioned across GTA IV, V, Online, VI materials | protected (mentions only; not depicted) |
| Las Venturas | city mentioned across GTA IV/TBOGT/Chinatown Wars/V/Online | protected (mentions only; not depicted) |
| Red County | mentioned in GTA IV ads and GTA V CB radio | protected |
| Flint County | mentioned in GTA IV / GTA Online | protected |
| Bone County | referenced in GTA IV stock footage; confirmed as a location in GTA Online (2024) | protected |
| Whetstone, Tierra Robada | no HD-universe page found | keep under R1 (story counties) but a rename would be low-risk |

### C. 1992 anachronism register (R7)

| SA label | Real counterpart | Real opening | HD treatment |
|---|---|---|---|
| The Camel's Toe | Luxor Las Vegas | 1993 | keep the brand; present as a 1992 construction site/soft launch, or accept a one-year fudge; do not rename (it anchors the pyramid joke) |
| Pirates in Men's Pants | Treasure Island | 1993 | same treatment; renaming would break the Strip's pirate/parody lineup |
| V-Rock Hotel | Hard Rock Hotel | 1995 | same treatment; the V-Rock brand itself debuts in GTA Vice City (2002), so the sign is a cross-universe in-joke either way |
| Las Venturas Airport | McCarran International until 2021, then Harry Reid International | name change 2021 | use the 1992-era identity; do not print "Harry Reid" anywhere in a 1992 world |
| (reference) | Luxor/Hard Rock/Treasure Island are the only documented post-1992 casino openings in the SA Strip set | | |

### D. Real-name exception register (R3c)

SA already carries these genuine real-world names; keep the exception set small and deliberate: Pershing Square (Los Angeles), Chinatown (San Francisco), Mulholland / Mulholland Drive (Los Angeles), Rodeo (Rodeo Drive echo), San Andreas Fault (real geological feature). Everything else should be fictionalised.

### E. Unsourced or inferred counterparts (grade B/C)

These rows carry no documented one-to-one real site in GTA Wiki and should be read as typological counterparts, not identifications: The Big Ear (real Big Ear telescope in Ohio supplies the name only; the structure is generic), Octane Springs (Kern River oil field is inferred), El Castillo del Diablo (generic Colorado Plateau sandstone), The Panopticon (no single site), Shady Cabin and Shady Creeks (generic Big Sur cabins/creeks), The Mako Span / Fallow Bridge / Martin Bridge / Frederick Bridge (generic bridge types; no documented real crossings), North Rock (unnamed outcrop), San Andreas Sound (artificial gameplay gate, no real body of water), East Bone County Town (no in-game name; HD label invented from Calico Basin/Blue Diamond), Badlands (mission title / fan usage, not a zone). Several GTA Wiki town attributions use "appears to be based on" and are fan inferences (Blueberry, Dillimore, Montgomery, Palomino Creek, Fern Ridge, Angel Pine); treat them as strong hypotheses (grade A-/B) rather than canon.

### F. Counterpart confidence summary

Roughly half the 168 rows have a documented counterpart or an unambiguous name calque (grade A); about a quarter are plausible inference from name/geography (grade B); the remainder are typological or intentionally invented for HD (grade C). The CSV wording carries the grade inline ("documented", "likely", "possibly", "not documented") so a consumer can filter.

## 11. Recommendations and decisions for the Lead

**Approve as the naming baseline**
1. Adopt Policy P (remake policy) and rules R1-R8 in section 3.
2. Adopt the 168-row label set: 131 keep, 18 rename, 7 merge, 6 delete.
3. Adopt the guard list in section 6 as a hard constraint on any later naming pass.
4. Adopt the tier budgets and junction grammar in section 9 for the map legend.

**Decisions that need a call**
1. **San Andreas Sound removal (design consequence).** If the real-geography build cannot include a water body between Red County and Las Venturas, retire the label (already a delete in the CSV) and gate Acts 2-5 with the Colorado River/Lake Mead crossing, the Verdant Meadows airstrip unlock and wanted-level logic. If the design keeps a gated sound for gameplay reasons, restore the name and the four Sound bridges as a "keep" family instead - this is the single largest naming/design coupling in the file.
2. **Area 69 vs Fort Zancudo.** GTA V's HD-universe Area-51 analogue is Fort Zancudo. Under Policy P we keep Area 69 (story-critical, in-world signage). If strict HD-continuity is preferred, rename to "Verdant Military Reservation" and keep "Area 69" as the colloquial name in dialogue only.
3. **Fort Carson real-name collision.** The town is named for Carson City/Rachel, but "Fort Carson" is also a real US Army base in Colorado. Recommend keep (fictional US, established SA name); alternative rename "Fort Callahan" if strict real-name avoidance is a project rule.
4. **Anachronistic casinos.** Recommend keep the three brands and handle the 1993/1995 opening dates as in-world 1992 construction/soft-launch fiction (R7). Alternative: replace the Camel's Toe with a period-correct pyramid-less property, which costs the Strip's strongest visual pun - not recommended.
5. **Venturas County addition.** Recommend approve (mirrors Clark County, gives Las Venturas a county-tier label). Alternative: leave the city unlabelled by county as in 3D - acceptable if the legend can live with an unlabelled city.
6. **Blaine County (GTA V) handling.** Recommend codex-only, no label printed over our five counties. Alternative: alias Blaine County to the northern Bone County edge, which risks two county labels over one polygon.
7. **Indigenous terrain layer (L5).** Recommend approve 4 names at terrain tier only (Tongva Hills, Tataviam Range, Chumash Coast, Yokuts Valley) using GTA V's real-ethnonym precedent; do not rename any story label.
8. **Confirm the cosmetic San Fierro renames** (Windy Windy Windy Windy Street -> Corkscrew Street; Downtown Square -> Union Plaza; Juniper Hill -> Laurel Hill). They do not touch story locations but they do change famous joke names, so they should be a conscious design choice.

**Integration / QA checklist for whoever wires the names to the map**
1. Every guard-list name exists in the label table, once.
2. Each row in the section 6 act table has at least one existing label in its region.
3. No two labels in the same viewport share an undifferentiated stem (automate a stem check on the final label table).
4. Tier character budgets enforced (section 9).
5. No label from the anachronism register appears on 1992 signage (section 10C).
6. hd_treatment values limited to keep/rename/merge/delete; renames/merges must have the proposed name populated.
7. County suffix consistency and junction grammar checked automatically.

## 12. Sources (retrieved 2026-12-01)

**GTA Wiki (Fandom), lore and counterpart pages** (Fandom blocks direct fetching; pages were read via the r.jina.ai text proxy):
- https://gta.fandom.com/wiki/State_of_San_Andreas_(3D_Universe)
- https://gta.fandom.com/wiki/Los_Santos_(3D_Universe)
- https://gta.fandom.com/wiki/San_Fierro_(3D_Universe)
- https://gta.fandom.com/wiki/Las_Venturas_(3D_Universe)
- https://gta.fandom.com/wiki/Red_County_(3D_Universe)
- https://gta.fandom.com/wiki/Flint_County_(3D_Universe)
- https://gta.fandom.com/wiki/Whetstone
- https://gta.fandom.com/wiki/Tierra_Robada
- https://gta.fandom.com/wiki/Bone_County_(3D_Universe)
- https://gta.fandom.com/wiki/San_Andreas_Sound
- https://gta.fandom.com/wiki/Los_Santos_County
- https://gta.fandom.com/wiki/San_Fierro_(HD_Universe)
- https://gta.fandom.com/wiki/Las_Venturas_(HD_Universe)
- https://gta.fandom.com/wiki/Radio_Stations_in_GTA_San_Andreas
- https://gta.fandom.com/wiki/Missions_in_GTA_San_Andreas
- Town/landmark pages: Blueberry, Dillimore, Montgomery_(3D_Universe), Palomino_Creek, Fern_Ridge, El_Quebrados, Aldea_Malvada, Verdant_Meadows_Airfield, Hunter_Quarry, The_Panopticon, Mount_Chiliad_(3D_Universe), Sherman_Dam, Regular_Tom, The_Big_Ear, Area_69_(3D_Universe), Grove_Street_(3D_Universe), Los_Santos_Freeway_(3D_Universe), Julius_Thruway, The_Mako_Span, Fallow_Bridge, Martin_Bridge, Frederick_Bridge, Badlands (mission).
- Brand pages: Ammu-Nation_(3D_Universe), Cluckin%27_Bell_(3D_Universe), Burger_Shot_(3D_Universe), The_Well_Stacked_Pizza_Co._(3D_Universe), 24/7, Pay_%27n%27_Spray, Wang_Cars.

**Game-data inventory**
- SAMP map zone names (168 zones): https://github.com/kristoisberg/samp-map-zones/blob/master/map-zones.inc
- GTABase GTA San Andreas map and locations guide: https://www.gtabase.com/gta-san-andreas/map-locations/

**Real-world references (Wikipedia)**
- Los Angeles; Los Angeles County; San Francisco; San Francisco Bay; Las Vegas; Paradise, Nevada; Clark County, Nevada; Las Vegas Strip; Fremont Street; Los Angeles County; Orange County, California; Central Valley (California); Kern River; Big Sur; Monterey County, California; San Mateo County, California; Hoover Dam; Lake Mead; Area 51; Rachel, Nevada; Bodie, California; Bridgeport, California; Sausalito, California; Tiburon, California; Foster City, California; Hollywood Sign; Pershing Square; Union Station (Los Angeles); Forth Bridge; Mount Diablo; Old Faithful.

**Workspace evidence used for the real-geography overlay**
- data/raw/tiger1992/ (TIGER/Line 1992 counties 06075, 06001, 06013, 06081, 06085, 06041, 06037, 06059, 32003)
- data/raw/dem/ (N34W117, N34W118, N34W119, N36W116, N36W122, N37W122, N37W123, N38W122)
- data/raw/download_log.txt

*Note: Rockstar has never published an official SA-to-real counterpart list; the mapping above is documented fan research plus geography, graded as described in section 10F.*

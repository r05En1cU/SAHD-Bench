#!/usr/bin/env python3
"""Extract 1990 Census STF1A tract/BNA points for California and Nevada.

Run with Python 3.9+ from any directory. Standard library only. Official source
files are cached beside this script and checked before every extraction.
"""

import csv
import hashlib
import json
import re
import shutil
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from urllib.request import Request, urlopen
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "population-cache"
CSV_PATH = ROOT / "stage2-population.csv"
PROVENANCE_PATH = ROOT / "stage2-population-provenance.json"
BASE = "https://www2.census.gov/census_1990/STF1A_ASCII/"
DICTIONARY = "TechDoc/STF1CRDD.ASC"
MANUAL = "TechDoc/D1-D90-S100-14-TECH.pdf"
SOURCE_SHA256 = {
    "90STF1A-CA.ZIP": "df75fe9f5e277af0cfc663df51606f61bb2a114638879dc4ec2079b3bedf1a78",
    "90STF1A-NV.ZIP": "0c7907cd0f1fce09d2181fdafa5a957ad16783f7dab9fcf012a162c7de6c3f12",
    DICTIONARY: "a3bbe6b91b9d6478520610b6ea1fab7da836623d5831492e65d02b04561333d3",
    MANUAL: "e76e8c9a4ee5036adb4781782299775d47d26734990f8673aa60b970b7d8ebcd",
}
# State FIPS, 1990 county-equivalents, STF1A tract/BNA records and census population.
STATES = {"CA": ("06", 58, 5858, 29760021), "NV": ("32", 17, 269, 1201833)}
FOCUS_COUNTIES = {
    "06001": "Alameda", "06013": "Contra Costa", "06037": "Los Angeles",
    "06041": "Marin", "06055": "Napa", "06075": "San Francisco",
    "06081": "San Mateo", "06085": "Santa Clara", "06095": "Solano",
    "06097": "Sonoma", "32003": "Clark",
}
COLUMNS = (
    "geoid", "state_fips", "county_fips", "tract_bna", "lon", "lat",
    "population", "land_km2", "density_per_km2",
)
# Official dictionary: (1-based start byte, width, implied decimal places).
EXPECTED_FIELDS = {
    "FILEID": (1, 8, 0), "STUSAB": (9, 2, 0), "SUMLEV": (11, 3, 0),
    "GEOCOMP": (14, 2, 0), "CHARITER": (16, 3, 0), "LOGRECNU": (19, 6, 0),
    "LOGRECPN": (25, 4, 0), "PARTREC": (29, 4, 0), "TRACTBNA": (52, 6, 2),
    "CNTY": (72, 3, 0), "STATEFP": (133, 2, 0), "AREALAND": (172, 10, 3),
    "INTPTLAT": (269, 9, 6), "INTPTLNG": (278, 10, 6), "POP100": (291, 9, 0),
}
LEVELS = {"tract_bna": b"140", "county": b"050", "state": b"040"}
RECORD_SIZE = 4808
HEADER_SIZE = 300


def require(condition, message):
    if not condition:
        raise ValueError(message)


def file_digest(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def artifact(path, sha256):
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size,
            "sha256": sha256}


def official_file(rel_url):
    url = BASE + rel_url
    target = CACHE / Path(rel_url).name
    expected = SOURCE_SHA256[rel_url]
    if not target.exists():
        temporary = target.with_name(target.name + ".download")
        with urlopen(Request(url, headers={"User-Agent": "1990-stf1a-population-extract/1.0"}),
                     timeout=120) as response, temporary.open("wb") as stream:
            shutil.copyfileobj(response, stream)
        require(file_digest(temporary) == expected, f"Unexpected content at {url}")
        temporary.replace(target)
    digest = file_digest(target)
    require(digest == expected, f"SHA-256 mismatch: verify or replace {target}")
    return target, {"url": url, **artifact(target, digest)}


def read_layout(dictionary):
    entries = re.findall(
        r"^G1 +([A-Z0-9]+) +(\d+) +[A-Z/]+ +(\d+) +(\d+) +(\d+)\b",
        dictionary.read_text(encoding="ascii"), re.MULTILINE,
    )
    fields = {name: (int(start), int(width), int(decimals))
              for name, width, start, _, decimals in entries if name in EXPECTED_FIELDS}
    require(fields == EXPECTED_FIELDS, "STF1CRDD.ASC does not match expected data layout")
    return fields


def read_state(abbr, archive, fields):
    state_fips, expected_counties, expected_tracts, expected_population = STATES[abbr]
    slices = {key: slice(start - 1, start - 1 + width)
              for key, (start, width, _) in fields.items()}

    def field(raw, name):
        return raw[slices[name]]

    def number(raw, name, pattern):
        value = field(raw, name)
        require(re.fullmatch(pattern, value) is not None,
                f"{abbr}: invalid {name} {value!r} at LOGRECNU {field(raw, 'LOGRECNU')!r}")
        return int(value)

    rows = []
    geoids = set()
    county_controls = {}
    county_sums = defaultdict(lambda: [0, 0, 0])  # tract count, people, land at native precision
    state_control = None
    member_entries = []
    zero_land_count = zero_land_population = 0
    expected_logrec = 1
    with ZipFile(archive) as zip_file:
        for member in sorted(zip_file.infolist(), key=lambda item: item.filename):
            require(re.fullmatch(fr"STF1Ax{abbr}-F\d{{2}}", member.filename) is not None,
                    f"Unexpected archive member: {member.filename}")
            digest = hashlib.sha256()
            record_count = 0
            part1 = None
            with zip_file.open(member) as stream:
                for raw in stream:
                    digest.update(raw)
                    record_count += 1
                    require(len(raw) == RECORD_SIZE + 2 and raw.endswith(b"\r\n"),
                            f"Unexpected record length at {member.filename}:{record_count}")
                    header = raw[:HEADER_SIZE]
                    level = field(header, "SUMLEV")
                    selected = (level in LEVELS.values() and field(header, "GEOCOMP") == b"00"
                                and field(header, "CHARITER") == b"000")
                    if field(header, "LOGRECPN") == b"0002":
                        require(part1 is not None and part1[:24] == header[:24]
                                and (not selected or part1[28:] == header[28:]),
                                f"Mismatched logical record pair in {member.filename}:{record_count}")
                        part1 = None
                        continue
                    require(part1 is None and field(header, "LOGRECPN") == b"0001"
                            and field(header, "PARTREC") == b"0002"
                            and field(header, "LOGRECNU") == f"{expected_logrec:06d}".encode(),
                            f"Unexpected record sequence in {member.filename}:{record_count}")
                    part1 = header
                    expected_logrec += 1
                    if not selected:
                        continue
                    require(field(header, "FILEID") == b"STF1A   "
                            and field(header, "STUSAB") == abbr.encode()
                            and field(header, "STATEFP") == state_fips.encode(),
                            f"Wrong state or product in {member.filename}")
                    pop = number(header, "POP100", rb"[0-9]{9}")
                    land = number(header, "AREALAND", rb"[0-9]{10}")
                    if level == LEVELS["state"]:
                        require(state_control is None, f"Duplicate {abbr} state record")
                        state_control = (pop, land)
                        continue
                    county = field(header, "CNTY").decode("ascii")
                    require(re.fullmatch(r"[0-9]{3}", county) is not None, f"Invalid county: {county!r}")
                    if level == LEVELS["county"]:
                        require(county not in county_controls, f"Duplicate {abbr} county {county}")
                        county_controls[county] = (pop, land)
                        continue
                    code = field(header, "TRACTBNA").decode("ascii")
                    require(re.fullmatch(r"[0-9]{4}(?:[0-9]{2}|  )", code) is not None,
                            f"Unexpected {abbr} tract/BNA code {code!r}")
                    tract = code.replace(" ", "0")
                    geoid = state_fips + county + tract
                    require(geoid not in geoids, f"Duplicate GEOID {geoid}")
                    geoids.add(geoid)
                    lat = number(header, "INTPTLAT", rb"[+][0-9]{8}")
                    lon = number(header, "INTPTLNG", rb"[-][0-9]{9}")
                    require(31_000_000 < lat < 43_000_000 and -126_000_000 < lon < -113_000_000,
                            f"Internal point out of regional bounds: {geoid}")
                    land_km2 = Decimal(land).scaleb(-fields["AREALAND"][2])
                    density = f"{Decimal(pop) / land_km2:.6f}" if land else ""
                    rows.append((geoid, state_fips, county, tract,
                                 f"{Decimal(lon).scaleb(-fields['INTPTLNG'][2]):.6f}",
                                 f"{Decimal(lat).scaleb(-fields['INTPTLAT'][2]):.6f}",
                                 pop, f"{land_km2:.3f}", density))
                    totals = county_sums[county]
                    totals[0] += 1
                    totals[1] += pop
                    totals[2] += land
                    if not land:
                        zero_land_count += 1
                        zero_land_population += pop
            require(part1 is None, f"Incomplete logical record in {member.filename}")
            require(member.file_size == record_count * (RECORD_SIZE + 2),
                    f"Member length mismatch in {member.filename}")
            member_entries.append({"name": member.filename, "uncompressed_bytes": member.file_size,
                                   "uncompressed_sha256": digest.hexdigest(),
                                   "zip_crc32": f"{member.CRC:08x}", "physical_records": record_count})

    require(len(rows) == expected_tracts and len(county_sums) == expected_counties
            and county_sums.keys() == county_controls.keys(), f"Incomplete {abbr} coverage")
    for county, (_, pop, land) in county_sums.items():
        require((pop, land) == county_controls[county],
                f"{abbr} county {county}: tract population/land do not equal STF1A county controls")
    state_pop = sum(totals[1] for totals in county_sums.values())
    state_land = sum(totals[2] for totals in county_sums.values())
    require((state_pop, state_land) == state_control and state_pop == expected_population,
            f"{abbr}: tract population/land do not equal STF1A state controls")
    focus = {state_fips + county: {"name": FOCUS_COUNTIES[state_fips + county],
                                  "tracts": stats[0], "population": stats[1]}
             for county, stats in sorted(county_sums.items()) if state_fips + county in FOCUS_COUNTIES}
    stats = {"state_fips": state_fips, "counties": len(county_sums), "tracts": len(rows),
             "population": state_pop, "land_km2": f"{Decimal(state_land).scaleb(-3):.3f}",
             "zero_land_tracts": zero_land_count, "zero_land_population": zero_land_population,
             "population_and_land_equal_all_county_and_state_controls": True,
             "focus_counties": focus}
    return rows, member_entries, stats


def main():
    CACHE.mkdir(exist_ok=True)
    dictionary, dictionary_source = official_file(DICTIONARY)
    _, manual_source = official_file(MANUAL)
    fields = read_layout(dictionary)
    rows, coverage, sources = [], {}, {}
    for abbr in STATES:
        archive, source = official_file(f"90STF1A-{abbr}.ZIP")
        state_rows, members, stats = read_state(abbr, archive, fields)
        rows.extend(state_rows)
        coverage[abbr] = stats
        sources[abbr] = {**source, "members": members}
    require(set(FOCUS_COUNTIES) == {key for state in coverage.values() for key in state["focus_counties"]},
            "Missing focus counties")

    tmp_csv = CACHE / "stage2-population.csv.tmp"
    with tmp_csv.open("w", encoding="ascii", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(COLUMNS)
        writer.writerows(sorted(rows))
    tmp_csv.replace(CSV_PATH)
    provenance = {
        "product": "U.S. Census Bureau, 1990 Census of Population and Housing, Summary Tape File 1A (STF1A), ASCII",
        "census_reference_date": "1990-04-01",
        "geography": "Entire California and Nevada; native 1990 Census tracts/block numbering areas (BNAs)",
        "source_index_url": BASE,
        "sources": {"archives": sources, "layout_dictionary": dictionary_source,
                    "technical_manual": manual_source},
        "layout": {"encoding": "ASCII", "physical_record_bytes_without_CRLF": RECORD_SIZE,
                   "first_header_bytes": HEADER_SIZE, "byte_indexing": "one-based, inclusive",
                   "select": {"SUMLEV": "140", "GEOCOMP": "00", "CHARITER": "000",
                              "LOGRECPN": "0001", "PARTREC": "0002"},
                   "control_summary_levels": {"050": "whole county", "040": "whole state"},
                   "fields": {name: {"start_byte": start, "end_byte": start + width - 1,
                                     "width": width, "implied_decimal_places": decimals}
                              for name, (start, width, decimals) in fields.items()}},
        "method": {
            "geoid": "STATEFP + CNTY + TRACTBNA, retaining leading zeros; turn a blank two-character tract suffix into 00",
            "coordinates": "INTPTLNG/INTPTLAT as native signed decimal degrees; no datum assigned or transformation applied. Census internal representative points, not computed geometric or population centroids.",
            "population": "POP100, the 100-percent population count (not an estimate or sample)",
            "land_km2": "AREALAND / 1000, retaining native 0.001 km² precision; water area excluded",
            "density_per_km2": "POP100 / land_km2, rounded to six decimals; empty for official zero land area (including populated rows); no substitution or imputation",
            "note": "Points represent tract/BNA totals and cannot locate all residents within a tract or delineate tract boundaries.",
        },
        "validation": {"unique_geoid_rows": len(rows), "coverage": coverage,
                       "physical_parts": "All logical record identifiers paired; geography header repeated exactly across selected parts."},
        "output": {**artifact(CSV_PATH, file_digest(CSV_PATH)), "columns": list(COLUMNS),
                   "encoding": "ASCII", "row_order": "lexicographic geoid", "rows": len(rows)},
        "script": artifact(Path(__file__).resolve(), file_digest(Path(__file__).resolve())),
    }
    tmp_provenance = CACHE / "stage2-population-provenance.json.tmp"
    tmp_provenance.write_bytes((json.dumps(provenance, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    tmp_provenance.replace(PROVENANCE_PATH)
    print(f"Wrote {len(rows):,} tracts/BNAs to {CSV_PATH.name} (SHA-256: {provenance['output']['sha256']})")
    for abbr, stats in coverage.items():
        print(f"{abbr}: {stats['tracts']:,} tracts/BNAs; {stats['counties']} counties; "
              f"{stats['population']:,} people; {stats['zero_land_tracts']} zero-land tracts/BNAs")


if __name__ == "__main__":
    main()

"""Read road chains from the original Census TIGER/Line 1992 CDs.

Archives are the Census Bureau's county ZIPs, not a reconstruction. Run
python stage2_tiger.py to cache the default CONUS counties and make a manifest.
Requires pyproj for the NAD27 -> WGS 84 coordinate transformation.
"""

from __future__ import annotations

import argparse
from array import array
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from math import isfinite
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import BinaryIO, Iterable, Iterator, TypedDict
from unicodedata import normalize
from urllib.request import Request, urlopen
from zipfile import ZipFile

from pyproj import Transformer


BASE_URL = "https://www2.census.gov/geo/tiger/TIGER1992/"
DOC_URL = BASE_URL + "Documentation/"
ROOT = Path(__file__).resolve().parent
CACHE_DIR = ROOT / "tiger92-cache"
MANIFEST_PATH = ROOT / "stage2-tiger-provenance.json"
GRID_NAME = "us_noaa_conus.tif"
GRID_URL = f"https://cdn.proj.org/{GRID_NAME}"
GRID_SHA256 = "44611d823c48e5347500ee6afe40ff33d2b88cf817bf59f705ed4a4c3bd687d7"
COUNTIES = {
    "06001": "Alameda, CA", "06013": "Contra Costa, CA",
    "06037": "Los Angeles, CA", "06039": "Madera, CA", "06041": "Marin, CA",
    "06043": "Mariposa, CA", "06053": "Monterey, CA", "06055": "Napa, CA",
    "06059": "Orange, CA", "06067": "Sacramento, CA", "06075": "San Francisco, CA",
    "06077": "San Joaquin, CA", "06079": "San Luis Obispo, CA", "06081": "San Mateo, CA",
    "06085": "Santa Clara, CA", "06095": "Solano, CA", "06097": "Sonoma, CA",
    "06109": "Tuolumne, CA", "06111": "Ventura, CA", "32003": "Clark, NV",
}
DEFAULT_COUNTIES = tuple(COUNTIES)

Point = tuple[float, float]
RawPoint = tuple[int, int]
BBox = tuple[float, float, float, float]


class RoadEdge(TypedDict):
    tlid: int
    cfcc: str
    name: str
    county_fips: str
    coords: list[Point]


def _fips(value: str | int) -> str:
    # Accept conventional five-character ZIP keys and unpadded integer FIPS codes.
    text = str(value)
    if not (3 <= len(text) <= 5 and text.isascii() and text.isdecimal()):
        raise ValueError(f"Invalid county FIPS: {value!r}")
    return text.zfill(5)


def _unique_counties(counties: Iterable[str | int]) -> tuple[str, ...]:
    if isinstance(counties, (str, int)):
        counties = (counties,)
    return tuple(dict.fromkeys(_fips(county) for county in counties))


def _download(url: str) -> bytes:
    request = Request(url, headers={"User-Agent": "TIGER1992-stage2-archive-verification/1.0"})
    with urlopen(request, timeout=90) as response:
        if response.status != 200:
            raise ValueError(f"Unexpected HTTP status {response.status} from {url}")
        return response.read()


def _save_atomically(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, prefix=path.name + ".", suffix=".part", delete=False) as handle:
        tmp = Path(handle.name)
        try:
            handle.write(data)
        except BaseException:
            handle.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def _zip_url(county: str) -> str:
    return f"{BASE_URL}{county[:2]}/{county}.zip"


def _verify_zip(zip_file: ZipFile, county: str) -> list[dict]:
    bad = zip_file.testzip()
    if bad is not None:
        raise ValueError(f"{county}: ZIP member failed CRC: {bad}")
    members = []
    for kind in ("1", "2"):
        name = f"TGR{county}.F5{kind}"
        info = zip_file.getinfo(name)
        with zip_file.open(info) as stream:
            header = stream.read(5).decode("ascii")
        if header != kind + "0005":
            raise ValueError(f"{name}: expected vintage code 0005; found {header!r}")
        members.append({
            "member": name,
            "record_type_and_version": header,
            "uncompressed_bytes": info.file_size,
            "crc32": f"{info.CRC:08x}",
            "member_timestamp_local_unspecified_zone": "%04d-%02d-%02dT%02d:%02d:%02d" % info.date_time,
        })
    return members


def _county_archive(county: str) -> Path:
    path = CACHE_DIR / f"{county}.zip"
    if not path.exists():
        data = _download(_zip_url(county))
        with ZipFile(BytesIO(data)) as zip_file:
            _verify_zip(zip_file, county)
        _save_atomically(path, data)
    return path


def _grid_path() -> Path:
    path = CACHE_DIR / GRID_NAME
    missing = not path.exists()
    data = _download(GRID_URL) if missing else path.read_bytes()
    if sha256(data).hexdigest() != GRID_SHA256:
        raise ValueError(f"Unexpected SHA-256 for NOAA NADCON grid {path}")
    if missing:
        _save_atomically(path, data)
    return path


@lru_cache(maxsize=1)
def _nad27_to_wgs84() -> Transformer:
    # PROJ database: NAD27 to WGS 84 (79), derived from EPSG:15851;
    # NADCON v4 CONUS shifts NAD27 to NAD83, treated here as WGS 84 at
    # the operation's stated 5 m nominal accuracy. Force one pinned grid
    # for every county, with no ballpark/zero-shift or network fallback.
    grid = _grid_path().resolve().as_posix()
    return Transformer.from_pipeline(
        "+proj=pipeline +step +proj=unitconvert +xy_in=deg +xy_out=rad "
        f'+step +proj=hgridshift +grids="{grid}" '
        "+step +proj=unitconvert +xy_in=rad +xy_out=deg"
    )


def _records(stream: BinaryIO, prefix: bytes, width: int) -> Iterator[bytes]:
    for index, line in enumerate(stream, start=1):
        record = line.rstrip(b"\r\n")
        if len(record) != width or not record.startswith(prefix):
            raise ValueError(f"Invalid TIGER/Line 1992 {prefix!r} record #{index}: "
                             f"expected {width} bytes, got {len(record)} ({record[:5]!r})")
        yield record


def _feature_name(record: bytes) -> str:
    # In order: directional prefix, feature name, feature type, directional
    # suffix (not all populated). Preserve archival capitalization and route
    # wording; normalize spacing and Unicode, but do not guess missing names.
    fields = (record[17:19], record[19:49], record[49:53], record[53:55])
    text = " ".join(field.decode("cp1252", errors="replace").strip() for field in fields)
    return " ".join(normalize("NFKC", text).split())


def _point(record: bytes, offset: int) -> RawPoint:
    return int(record[offset:offset + 10]), int(record[offset + 10:offset + 19])


def _shape_points(stream: BinaryIO, road_ids: set[int]) -> dict[int, list[tuple[int, list[RawPoint]]]]:
    by_tlid: dict[int, list[tuple[int, list[RawPoint]]]] = {}
    for record in _records(stream, b"20005", 208):
        tlid = int(record[5:15])
        if tlid not in road_ids:
            continue
        seq = int(record[15:18])
        points = [_point(record, offset) for offset in range(18, 208, 19)]
        # The zero pairs are unused trailing slots, not coordinates.
        while points and points[-1] == (0, 0):
            points.pop()
        if not points or (0, 0) in points:
            raise ValueError(f"Invalid shape-point padding for TLID {tlid}, sequence {seq}")
        by_tlid.setdefault(tlid, []).append((seq, points))
    return by_tlid


def _batch_project(chains: list[tuple[bytes, int, list[RawPoint]]], transformer: Transformer):
    longitudes = array("d", (lon / 1_000_000 for _, _, points in chains for lon, _ in points))
    latitudes = array("d", (lat / 1_000_000 for _, _, points in chains for _, lat in points))
    lons, lats = transformer.transform(longitudes, latitudes, errcheck=True)
    pairs = list(zip(lons, lats))
    offset = 0
    for record, tlid, points in chains:
        end = offset + len(points)
        yield record, tlid, pairs[offset:end]
        offset = end


def _intersects(coords: list[Point], bbox: BBox) -> bool:
    west, south, east, north = bbox
    # Outcode/trivial rejects; use Liang-Barsky only when a candidate segment
    # crosses opposing edges or spans a corner without any vertex inside.
    def outcode(point):
        x, y = point
        return (1 if x < west else 2 if x > east else 0) | (4 if y < south else 8 if y > north else 0)

    a = coords[0]
    code_a = outcode(a)
    if not code_a:
        return True
    for b in coords[1:]:
        code_b = outcode(b)
        if not code_b:
            return True
        if not (code_a & code_b):
            x, y = a
            dx, dy = b[0] - x, b[1] - y
            lo, hi = 0.0, 1.0
            for p, q in ((-dx, x - west), (dx, east - x), (-dy, y - south), (dy, north - y)):
                if p == 0:
                    if q < 0:
                        break
                elif p < 0:
                    lo = max(lo, q / p)
                else:
                    hi = min(hi, q / p)
                if lo > hi:
                    break
            else:
                return True
        a, code_a = b, code_b
    return False


def iter_edges(counties: Iterable[str | int], bbox: BBox | None = None) -> Iterator[RoadEdge]:
    """Yield one dict per county road chain (raw CFCC A*, including unnamed).

    coords contain every (longitude, latitude) vertex in WGS 84 order, start
    node then sorted F52 shape points then end node. bbox is optionally
    (west, south, east, north) in WGS 84; returns whole intersecting chains,
    not clipped geometry. County-boundary TLIDs can appear in multiple
    input archives and are retained with their respective county FIPS.
    Supported coordinates are CONUS (NOAA NADCON CONUS grid coverage).
    """
    if bbox is not None:
        bbox = tuple(bbox)
        if (len(bbox) != 4 or not all(map(isfinite, bbox)) or
                not -180 <= bbox[0] <= bbox[2] <= 180 or not -90 <= bbox[1] <= bbox[3] <= 90):
            raise ValueError("Expected WGS84 bbox (west, south, east, north) in decimal degrees")
    codes = _unique_counties(counties)
    if not codes:
        return
    transformer = _nad27_to_wgs84()
    for county in codes:
        base = f"TGR{county}.F5"
        with ZipFile(_county_archive(county)) as archive:
            with archive.open(base + "1") as stream:
                road_ids = {int(record[5:15]) for record in _records(stream, b"10005", 228)
                            if record[55:56] == b"A"}
            with archive.open(base + "2") as stream:
                shapes = _shape_points(stream, road_ids)
            del road_ids
            with archive.open(base + "1") as stream:
                batch = []
                for record in _records(stream, b"10005", 228):
                    if record[55:56] != b"A":
                        continue
                    tlid = int(record[5:15])
                    start, end = _point(record, 190), _point(record, 209)
                    points = [start]
                    for seq, (actual, shape) in enumerate(sorted(shapes.get(tlid, ())), 1):
                        if actual != seq:
                            raise ValueError(f"{county}: unexpected shape seq {actual} for TLID {tlid} (expected {seq})")
                        points.extend(shape)
                    points.append(end)
                    batch.append((record, tlid, points))
                    if len(batch) == 4096:
                        yield from _edge_rows(batch, county, bbox, transformer)
                        batch.clear()
                if batch:
                    yield from _edge_rows(batch, county, bbox, transformer)


def _edge_rows(batch, county: str, bbox: BBox | None, transformer: Transformer) -> Iterator[RoadEdge]:
    for record, tlid, coords in _batch_project(batch, transformer):
        if bbox is None or _intersects(coords, bbox):
            yield {"tlid": tlid, "cfcc": record[55:58].decode("ascii"),
                   "name": _feature_name(record), "county_fips": county, "coords": coords}


def _archive_evidence(county: str) -> dict:
    path = _county_archive(county)
    with ZipFile(path) as archive:
        records = _verify_zip(archive, county)
        count = len(archive.infolist())
    return {"county_fips": county, "county": COUNTIES.get(county), "source_url": _zip_url(county),
            "cache_path": f"{CACHE_DIR.name}/{path.name}", "bytes": path.stat().st_size,
            "sha256": sha256(path.read_bytes()).hexdigest(), "zip_members": count,
            "all_members_crc_verified": True, "road_geometry_records": records}


def write_manifest(counties: Iterable[str | int] = DEFAULT_COUNTIES, path: Path = MANIFEST_PATH) -> None:
    _grid_path()
    with ThreadPoolExecutor(max_workers=6) as executor:
        archives = list(executor.map(_archive_evidence, _unique_counties(counties)))
    manifest = {
        "source": "U.S. Census Bureau original TIGER/Line Files, 1992, vintage 0005",
        "source_index": BASE_URL,
        "release_notes": BASE_URL + "Readme.txt",
        "archive_origin": "Original 1992 CD-ROMs issued in 1993 and 1994, repackaged by the Census Bureau by county.",
        "original_documentation": {
            "version": DOC_URL + "CHAPTER2.txt",
            "geometry_and_datum": DOC_URL + "CHAPTER3.txt",
            "record_layout": DOC_URL + "CHAPTER6.txt",
            "CFCC": DOC_URL + "APPENDXE.txt",
        },
        "record_filter": "F51 CFCC first character A; shape vertices from F52 joined by TLID and RTSQ. Blank names preserved.",
        "source_crs": {"id": "EPSG:4267", "name": "NAD27", "coordinate_encoding": "signed integers in millionths of a degree"},
        "output_crs": {"id": "EPSG:4326", "name": "WGS 84", "axis_order": "longitude, latitude"},
        "operation": {
            "name": "NAD27 to WGS 84 (79)", "id": "DERIVED_FROM(EPSG):15851",
            "nominal_accuracy_m": 5,
            "note": "NOAA CONUS NADCON grid shifts NAD27 to NAD83; NAD83 is treated as WGS 84 within the operation's stated accuracy. This is operation accuracy only, not accuracy of the archived TIGER road drawing.",
            "grid": {"source_url": GRID_URL, "cache_path": f"{CACHE_DIR.name}/{GRID_NAME}",
                     "sha256": GRID_SHA256, "published_checksum_catalog": "https://cdn.proj.org/files.geojson"},
        },
        "archives": archives,
    }
    _save_atomically(path, (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--counties", nargs="+", default=DEFAULT_COUNTIES, help="County FIPS codes (default: all stage 2 counties)")
    args = parser.parse_args()
    written = _unique_counties(args.counties)
    write_manifest(written)
    print(f"Verified {len(written)} original county ZIPs; wrote {MANIFEST_PATH.name}")


if __name__ == "__main__":
    main()

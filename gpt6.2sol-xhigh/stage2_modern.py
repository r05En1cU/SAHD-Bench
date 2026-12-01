"""Stage 2: use 2025 TIGER/Line ROADS to corroborate existing historical lines.

Inputs and indexes are in real, unwarped source coordinates. A match is only
spatial evidence for a historical line, never permission to use a modern line
as an output centerline or to infer that a street existed in 1992.

Run python stage2_modern.py --download to obtain missing original ZIPs and
regenerate the reproducible source manifest. Without --download the CLI
rebuilds the manifest offline from the existing ZIPs.
"""

from __future__ import annotations

import argparse
from collections import Counter
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import shutil
from tempfile import NamedTemporaryFile
from urllib.request import Request, urlopen
from zipfile import ZipFile

import numpy as np
import pyogrio
import shapely
from shapely import STRtree
from shapely.geometry import LineString, MultiLineString

YEAR = 2025
SOURCE_CRS = "EPSG:4269"
INDEX_CRS = "EPSG:3310"
FIPS_COUNTIES = {
    "06075": "San Francisco County, California",
    "06081": "San Mateo County, California",
    "06037": "Los Angeles County, California",
    "06059": "Orange County, California",
    "32003": "Clark County, Nevada",
}
ROAD_MTFCC = {
    "S1100": "Primary Road",
    "S1200": "Secondary Road",
    "S1400": "Local Neighborhood Road, Rural Road, City Street",
    "S1630": "Ramp",
    "S1640": "Service Drive usually along a limited access highway",
    "S1730": "Alley",
}
MATCH_TOLERANCE_M = 35.0
MATCH_MAX_ANGLE_DEG = 35.0
MATCH_MIN_FRACTION = 0.70

_SOURCE_DIRECTORY = f"https://www2.census.gov/geo/tiger/TIGER{YEAR}/ROADS/"
_RELEASE_PAGE = "https://www.census.gov/geographies/mapping-files/2025/geo/tiger-line-file.html"
_MTFCC_REFERENCE = "https://www.census.gov/library/reference/code-lists/mt-feature-class-codes.html"
_HERE = Path(__file__).resolve().parent
_CACHE_DIR = _HERE / "modern-road-cache"
_PROVENANCE = _HERE / "stage2-modern-provenance.json"


def _archive_name(fips: str) -> str:
    return f"tl_{YEAR}_{fips}_roads.zip"


def _download_missing(cache_dir: Path) -> None:
    cache_dir.mkdir(parents=True, exist_ok=True)
    for fips in FIPS_COUNTIES:
        archive = cache_dir / _archive_name(fips)
        if archive.is_file():
            continue
        request = Request(
            _SOURCE_DIRECTORY + archive.name,
            headers={"User-Agent": "TIGER-ROADS-stage2/1.0"},
        )
        temporary = None
        try:
            with NamedTemporaryFile(dir=cache_dir, suffix=".part", delete=False) as output:
                temporary = Path(output.name)
                with urlopen(request, timeout=60) as response:
                    shutil.copyfileobj(response, output)
            with ZipFile(temporary) as archive_zip:
                for extension in (".shp", ".shx", ".dbf", ".prj"):
                    archive_zip.getinfo(archive.stem + extension)
                bad_member = archive_zip.testzip()
                if bad_member is not None:
                    raise ValueError(f"Invalid ZIP member: {bad_member}")
            temporary.replace(archive)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)


def _load_county(archive: Path) -> tuple[STRtree, dict]:
    if not archive.is_file():
        raise FileNotFoundError(f"Missing {archive}; run python stage2_modern.py --download")
    uri = f"zip://{archive.resolve().as_posix()}!{archive.stem}.shp"
    roads = pyogrio.read_dataframe(uri, columns=["MTFCC"])
    if roads.crs is None or roads.crs.to_epsg() != 4269:
        raise ValueError(f"Expected {SOURCE_CRS} in {archive.name}, got {roads.crs}")
    raw_counts = Counter(roads["MTFCC"].fillna("(missing)"))
    retained = roads.loc[roads["MTFCC"].isin(ROAD_MTFCC)]
    projected = retained.geometry.to_crs(INDEX_CRS).to_numpy()
    parts, feature_indices = shapely.get_parts(projected, return_index=True)
    lengths = shapely.length(parts)
    usable = (shapely.get_type_id(parts) == 1) & np.isfinite(lengths) & (lengths > 0)
    parts = parts[usable]
    if not len(parts):
        raise ValueError(f"No usable motor-road lines found in {archive.name}")
    retained_codes = retained["MTFCC"].to_numpy()
    indexed_feature_indices = np.unique(feature_indices[usable])
    indexed_counts = Counter(retained_codes[indexed_feature_indices])
    indexed_part_counts = Counter(retained_codes[feature_indices[usable]])
    counts = {
        "source_crs": SOURCE_CRS,
        "source_features": len(roads),
        "source_features_by_mtfcc": dict(sorted(raw_counts.items())),
        "retained_mtfcc_features": len(retained),
        "indexed_features": len(indexed_feature_indices),
        "indexed_features_by_mtfcc": {code: indexed_counts[code] for code in ROAD_MTFCC},
        "indexed_line_parts": len(parts),
        "indexed_line_parts_by_mtfcc": {code: indexed_part_counts[code] for code in ROAD_MTFCC},
    }
    return STRtree(parts), counts


@lru_cache(maxsize=1)
def _load_indexes() -> tuple[dict[str, STRtree], dict[str, dict]]:
    indexes, counts = {}, {}
    for fips in FIPS_COUNTIES:
        indexes[fips], counts[fips] = _load_county(_CACHE_DIR / _archive_name(fips))
    return indexes, counts


def modern_indexes() -> dict[str, STRtree]:
    """Return one EPSG:3310 line STRtree per five-character county FIPS.

    Uses the 2025 county ROADS archives in modern-road-cache, filtering out all
    classes other than ROAD_MTFCC. Treat each cached tree as read-only. This
    function does no network I/O or file writes.
    """
    indexes, _ = _load_indexes()
    return indexes.copy()


def _line_segments(geometries: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return the start and end XY of every segment, never joining road parts."""
    parts = shapely.get_parts(geometries)
    coords, owners = shapely.get_coordinates(parts, return_index=True)
    same_part = owners[:-1] == owners[1:]
    return coords[:-1][same_part], coords[1:][same_part]


def _union_length(starts: np.ndarray, ends: np.ndarray) -> float:
    """Count overlapping intervals only once (e.g. divided modern roads)."""
    covered, right = 0.0, 0.0
    for i in np.argsort(starts):
        if ends[i] > right:
            covered += ends[i] - max(starts[i], right)
            right = ends[i]
    return covered


def _covered_segment_length(
    start: np.ndarray,
    direction: np.ndarray,
    length: float,
    modern_start: np.ndarray,
    modern_direction: np.ndarray,
    modern_length: np.ndarray,
    tolerance: float,
    min_abs_cosine: float,
) -> float:
    # The historical segment is start + d * direction, 0 <= d <= length.
    # Project it onto each modern segment's tangent and normal. Its covered
    # interval lies within both [0, modern_length] and [-tolerance, tolerance]
    # respectively, i.e. a flat-ended corridor with a compatible direction.
    along_rate = modern_direction @ direction
    aligned = np.abs(along_rate) >= min_abs_cosine
    v = modern_direction[aligned]
    a = along_rate[aligned]
    offset = start - modern_start[aligned]
    along = np.einsum("ij,ij->i", v, offset)
    x0, x1 = -along / a, (modern_length[aligned] - along) / a
    lo = np.maximum(0.0, np.minimum(x0, x1))
    hi = np.minimum(length, np.maximum(x0, x1))

    across = v[:, 0] * offset[:, 1] - v[:, 1] * offset[:, 0]
    across_rate = v[:, 0] * direction[1] - v[:, 1] * direction[0]
    nonparallel = np.abs(across_rate) > 1e-12
    y0 = (-tolerance - across[nonparallel]) / across_rate[nonparallel]
    y1 = (tolerance - across[nonparallel]) / across_rate[nonparallel]
    lo[nonparallel] = np.maximum(lo[nonparallel], np.minimum(y0, y1))
    hi[nonparallel] = np.minimum(hi[nonparallel], np.maximum(y0, y1))
    has_coverage = (hi > lo) & (nonparallel | (np.abs(across) <= tolerance))
    return _union_length(lo[has_coverage], hi[has_coverage])


def matched_modern_fraction(
    index: STRtree,
    historical_line: LineString | MultiLineString,
    *,
    tolerance_m: float = MATCH_TOLERANCE_M,
    max_angle_deg: float = MATCH_MAX_ANGLE_DEG,
) -> float:
    """Return the fraction of the historical line length corroborated by modern roads.

    Both inputs must be in unwarped EPSG:3310 (metres). A historical segment
    is covered within a flat-ended corridor of a modern segment whose heading
    agrees within max_angle_deg, ignoring digitizing direction. We union all
    covered intervals, dividing by the whole historical line length. Crossings
    above the heading threshold and simple endpoint proximity do not match.
    """
    if not math.isfinite(tolerance_m) or tolerance_m <= 0:
        raise ValueError("tolerance_m must be positive and finite")
    if not math.isfinite(max_angle_deg) or not 0 <= max_angle_deg < 90:
        raise ValueError("max_angle_deg must be in [0, 90)")
    if not isinstance(historical_line, (LineString, MultiLineString)):
        raise TypeError("historical_line must be a Shapely LineString or MultiLineString")
    if historical_line.is_empty:
        return 0.0
    start, end = _line_segments(np.asarray([historical_line], dtype=object))
    delta = end - start
    length = np.hypot(delta[:, 0], delta[:, 1])
    if not np.isfinite(length).all():
        raise ValueError("historical_line contains non-finite coordinates")
    use = length > 0
    total = float(length.sum())
    if total <= 0:
        return 0.0
    hits = index.query(historical_line, predicate="dwithin", distance=tolerance_m)
    if not len(hits):
        return 0.0
    mstart, mend = _line_segments(index.geometries.take(hits))
    mdelta = mend - mstart
    mlength = np.hypot(mdelta[:, 0], mdelta[:, 1])
    m_use = np.isfinite(mlength) & (mlength > 0)
    mstart, mdelta, mlength = mstart[m_use], mdelta[m_use], mlength[m_use]
    mdir = mdelta / mlength[:, None]
    # Allow roundoff at zero degrees when comparing two normalized directions.
    cosine = min(math.cos(math.radians(max_angle_deg)), 1.0 - 1e-14)
    covered = sum(
        _covered_segment_length(a, d / size, size, mstart, mdir, mlength, tolerance_m, cosine)
        for a, d, size in zip(start[use], delta[use], length[use])
    )
    fraction = float(covered) / total
    return 1.0 if fraction >= 1.0 - 1e-12 else fraction


def is_matched(
    index: STRtree,
    historical_line: LineString | MultiLineString,
    *,
    tolerance_m: float = MATCH_TOLERANCE_M,
    max_angle_deg: float = MATCH_MAX_ANGLE_DEG,
    min_fraction: float = MATCH_MIN_FRACTION,
) -> bool:
    """Return whether the matched historical length fraction meets min_fraction."""
    if not math.isfinite(min_fraction) or not 0 < min_fraction <= 1:
        raise ValueError("min_fraction must be in (0, 1]")
    return matched_modern_fraction(
        index, historical_line, tolerance_m=tolerance_m, max_angle_deg=max_angle_deg
    ) >= min_fraction


def _write_provenance() -> None:
    _, counts = _load_indexes()
    counties = {}
    for fips, county in FIPS_COUNTIES.items():
        archive = _CACHE_DIR / _archive_name(fips)
        with archive.open("rb") as source:
            sha256 = hashlib.file_digest(source, "sha256").hexdigest()
        counties[fips] = {
            "county": county,
            "url": _SOURCE_DIRECTORY + archive.name,
            "cache_file": archive.relative_to(_HERE).as_posix(),
            "zip_bytes": archive.stat().st_size,
            "zip_sha256": sha256,
            **counts[fips],
        }
    provenance = {
        "publisher": "US Census Bureau",
        "dataset": "TIGER/Line Shapefiles, County-based All Roads (ROADS)",
        "release_year": YEAR,
        "official_release_page": _RELEASE_PAGE,
        "source_directory": _SOURCE_DIRECTORY,
        "mtfcc_reference": _MTFCC_REFERENCE,
        "included_motor_road_mtfcc": ROAD_MTFCC,
        "index_crs": INDEX_CRS,
        "coordinate_space": "Real source coordinates before any design warp",
        "projection_note": "EPSG:3310 is used consistently for matching; Clark County is outside its designated area of use.",
        "match": {
            "tolerance_m": MATCH_TOLERANCE_M,
            "max_angle_deg": MATCH_MAX_ANGLE_DEG,
            "min_historical_length_fraction": MATCH_MIN_FRACTION,
            "method": "Union of historical segment lengths inside direction-compatible flat-ended modern segment corridors, divided by total historical line length.",
            "use_constraint": "Corroborates historical geometry only; no unfiltered modern road geometry is an output backbone.",
        },
        "counties": counties,
    }
    _PROVENANCE.write_text(json.dumps(provenance, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true", help="Download missing original Census ZIP archives.")
    args = parser.parse_args()
    if args.download:
        _download_missing(_CACHE_DIR)
    _write_provenance()


if __name__ == "__main__":
    main()

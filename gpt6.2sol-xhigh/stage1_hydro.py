"""Stage 1 only: depression certification, float32 conditioning, and D8 rivers.

The input masks must be disjoint. The ocean is authoritative and unchanged;
initial non-ocean gaps are unverified inland-water candidates, not ocean.
No terrain, water polygon, or path is drawn independently of the grid.
"""
from collections import defaultdict
import heapq
import math

import numpy as np
from rasterio.features import shapes
from scipy import ndimage as ndi
from shapely.geometry import LineString, Point, shape
from shapely.ops import unary_union


# Column offset, row offset, and ESRI D8 direction code.
_D8 = ((1, 0, 1), (1, 1, 2), (0, 1, 4), (-1, 1, 8),
       (-1, 0, 16), (-1, -1, 32), (0, -1, 64), (1, -1, 128))
_N8 = np.ones((3, 3), dtype=bool)
_INF32 = np.float32(np.inf)


def _priority_flood(z, ocean):
    """Independent priority floods for exact spill and minimum strict elevation.

    Exact growth uses max(raw child, parent); strict growth uses
    max(raw child, next_float32(parent)). Both are monotone transfer functions
    so first discovery from each min-heap attains the minimum over all ocean
    paths. Keeping separate heaps prevents epsilon growth from biasing sill
    levels, or a lower exact spill from forcing an unnecessarily large raise.
    """
    height, width = z.shape
    stride = width + 2
    raw = np.pad(z, 1).ravel()
    outside = ~np.pad(~ocean, 1).ravel()
    coast = ocean & ndi.binary_dilation(~ocean, structure=_N8)
    rr, cc = np.nonzero(coast)
    seeds = [(float(z[r, c]), int((r + 1)*stride + c + 1)) for r, c in zip(rr, cc)]
    offsets = [dy*stride + dx for dx, dy, _ in _D8]
    push, pop = heapq.heappush, heapq.heappop

    def flood(strict):
        visited, result, pq = outside.copy(), raw.copy(), list(seeds)
        heapq.heapify(pq)
        while pq:
            h, i = pop(pq)
            next_h = None
            for di in offsets:
                j = i + di
                if visited[j]:
                    continue
                visited[j] = True
                raw_j = float(raw[j])
                if raw_j > h:
                    level = raw_j
                elif not strict:
                    level = h
                else:
                    if next_h is None:
                        next_h = float(np.nextafter(np.float32(h), _INF32))
                        if not math.isfinite(next_h):
                            raise ValueError('strict routing overflows float32')
                    level = next_h
                result[j] = level
                push(pq, (level, j))
        if not visited.all():
            raise ValueError('every non-ocean cell needs a route to the ocean mask')
        return result.reshape(height + 2, stride)[1:-1, 1:-1].copy()

    return flood(False), flood(True)


def _lakes(raw, spill, land, ocean, d, tx, make_feature, min_area, min_depth):
    # Separate certification from the epsilon surface: a flat with a strict
    # routing gradient is not a depression. By the minimax recurrence, every
    # D8-connected component of strictly filled cells has one spill level.
    depth = spill.astype(np.float64) - raw
    wet = ~ocean & (depth > 0)
    labels, count = ndi.label(wet, structure=_N8)
    wet_labels = labels[wet]
    sizes = np.bincount(wet_labels, minlength=count + 1)
    volume = np.bincount(wet_labels, weights=depth[wet], minlength=count + 1) * d*d
    max_depth = np.zeros(count + 1)
    np.maximum.at(max_depth, wet_labels, depth[wet])
    spill_lo = np.full(count + 1, np.inf)
    spill_hi = np.full(count + 1, -np.inf)
    np.minimum.at(spill_lo, wet_labels, spill[wet])
    np.maximum.at(spill_hi, wet_labels, spill[wet])
    if not np.array_equal(spill_lo[1:], spill_hi[1:]):
        raise RuntimeError('depression component has unequal certified spill levels')
    # Small/depthless DEM artifacts do not become lakes. An input inland-water
    # gap can retain water below the size cutoff, but only if truly submerged.
    prior = np.bincount(labels[(~land) & wet], minlength=count + 1)
    selected = (max_depth >= min_depth) & ((sizes*d*d >= min_area) | (prior > 0))
    selected[0] = False
    ids = np.zeros(count + 1, dtype=np.int32)
    old_ids = np.flatnonzero(selected)
    ids[old_ids] = np.arange(1, len(old_ids) + 1, dtype=np.int32)
    lake_ids = ids[labels]
    dry_land = ~ocean & (lake_ids == 0)
    pieces = defaultdict(list)
    if old_ids.size:
        for geom, idx in shapes(lake_ids, mask=lake_ids > 0, connectivity=4, transform=tx):
            p = shape(geom)
            # A raster ring can self-touch at a pixel corner. This repair has
            # no area tolerance beyond roundoff, and never smooths boundaries.
            pieces[int(idx)].append(p if p.is_valid else p.buffer(0))
    features = []
    for old in old_ids:
        i = int(ids[old])
        polygon = unary_union(pieces[i])
        cells = int(sizes[old])
        area = float(cells*d*d)
        if (not polygon.is_valid or polygon.geom_type not in ('Polygon', 'MultiPolygon')
                or not math.isclose(polygon.area, area, rel_tol=1e-10)):
            raise RuntimeError('lake vector does not match certified grid area')
        features.append(make_feature(
            polygon, 'lake', id=f'L{i:03d}', lake_id=i, cells=cells,
            area_m2=area, area_km2=area/1e6, surface_m=float(spill_lo[old]),
            mean_depth_m=float(volume[old]/area), max_depth_m=float(max_depth[old]),
            storage_m3=float(volume[old]), initial_water_cells=int(prior[old]),
            certification='raw DEM below ocean minimax spill; IDs in lake_id raster',
        ))
    return dry_land, lake_ids, features, depth, int(count)


def _d8_flow(z, ocean, d):
    """Steepest strictly downhill D8 across the actual delivered float32 DEM."""
    elevation = z.astype(np.float64)
    nrows, ncols = z.shape
    index = np.arange(z.size, dtype=np.int32).reshape(z.shape)
    best = np.zeros(z.shape, dtype=np.float64)
    code = np.zeros(z.shape, dtype=np.uint8)
    receiver = np.full(z.shape, -1, dtype=np.int32)
    domain = ~ocean
    for dx, dy, value in _D8:
        a = (slice(max(0, -dy), min(nrows, nrows-dy)),
             slice(max(0, -dx), min(ncols, ncols-dx)))
        b = (slice(max(0, dy), min(nrows, nrows+dy)),
             slice(max(0, dx), min(ncols, ncols+dx)))
        slope = (elevation[a] - elevation[b]) / (d*math.hypot(dx, dy))
        improve = domain[a] & (slope > best[a])
        best[a][improve] = slope[improve]
        code[a][improve] = value
        receiver[a][improve] = index[b][improve]
    sites = np.flatnonzero(domain.ravel())
    recv = receiver.ravel()
    if (recv[sites] < 0).any() or not np.all(z.ravel()[sites] > z.ravel()[recv[sites]]):
        raise RuntimeError('non-ocean cell without a strictly descending D8 receiver')
    upstream_last = sites[np.argsort(z.ravel()[sites], kind='stable')]
    return code, recv, upstream_last


def _accumulate(recv, upstream_last, dry_land, ocean):
    """Unit-cell D8 accumulation for full and lake-free marine catchments."""
    sea = ocean.ravel()
    dry = dry_land.ravel()
    mouth = np.full(recv.size, -1, dtype=np.int32)
    mouth[sea] = np.flatnonzero(sea)
    for i in upstream_last:
        if dry[i]:
            mouth[i] = mouth[recv[i]]
    total = np.zeros(recv.size, dtype=np.uint32)
    marine = np.zeros_like(total)
    total[upstream_last] = 1
    marine[(mouth >= 0) & dry] = 1
    for i in upstream_last[::-1]:
        j = recv[i]
        total[j] += total[i]
        if mouth[i] >= 0:
            marine[j] += marine[i]
    if (int(total[sea].sum()) != len(upstream_last)
            or int(marine[sea].sum()) != int(np.count_nonzero((mouth >= 0) & dry))):
        raise RuntimeError('D8 catchment tally is not conserved at the ocean')
    return total, marine, mouth


def _river_features(z, dry_land, ocean, recv, marine, mouth, order, d, tx,
                    make_feature, min_cells):
    ncol = z.shape[1]
    z = z.ravel().astype(np.float64)
    sea = ocean.ravel()
    channel = dry_land.ravel() & (mouth >= 0) & (marine >= min_cells)
    channel_cells = np.flatnonzero(channel)
    targets = recv[channel_cells]
    if not np.all(channel[targets] | sea[targets]):
        raise RuntimeError('accumulation-threshold network is not downstream-closed')
    indegree = np.bincount(targets, minlength=z.size)
    starts = np.flatnonzero(channel & (indegree != 1))
    outlets = np.unique(targets[sea[targets]])
    # Strahler order from the selected-channel DAG, not from raw area classes.
    max_input = np.zeros(z.size, dtype=np.uint8)
    max_ties = np.zeros_like(max_input)
    stream_order = np.zeros_like(max_input)
    for i in order[::-1][channel[order[::-1]]]:
        rank = max(1, int(max_input[i]) + int(max_ties[i] >= 2))
        stream_order[i] = rank
        j = recv[i]
        if max_input[j] < rank:
            max_input[j], max_ties[j] = rank, 1
        elif max_input[j] == rank:
            max_ties[j] += 1

    def coords(i):
        r, c = divmod(int(i), ncol)
        return tx*(c + .5, r + .5)

    def nid(i):
        r, c = divmod(int(i), ncol)
        return f'N{r}-{c}'

    def oid(i):
        r, c = divmod(int(i), ncol)
        return f'O{r}-{c}'

    def stream_node(i):
        if sea[i]:
            return 'river_mouth'
        return 'river_source' if indegree[i] == 0 else 'river_confluence'

    by_start = {int(i): f'R{k:04d}' for k, i in enumerate(starts, 1)}
    features = []
    edges_emitted = 0
    lengths = []
    drops = []
    for start in starts:
        path = [int(start)]
        i = int(recv[start])
        while not sea[i] and indegree[i] == 1:
            path.append(i)
            i = int(recv[i])
        path.append(i)
        idx = np.asarray(path, dtype=np.int32)
        rows, cols = idx // ncol, idx % ncol
        dr, dc = np.abs(np.diff(rows)), np.abs(np.diff(cols))
        edge_drops = -np.diff(z[idx])
        if (not np.all((dr <= 1) & (dc <= 1) & ((dr + dc) > 0))
                or not np.all(edge_drops > 0)):
            raise RuntimeError('exported line has a non-D8 or non-descending edge')
        line = LineString([coords(v) for v in path])
        lengths.append(line.length)
        drops.append(float(edge_drops.min()))
        edges_emitted += len(path) - 1
        last_land = path[-2]
        features.append(make_feature(
            line, 'river', id=by_start[int(start)], from_node=nid(start), to_node=nid(i),
            downstream_id=None if sea[i] else by_start[i], outlet_id=oid(mouth[start]),
            from_rc=[int(rows[0]), int(cols[0])], to_rc=[int(rows[-1]), int(cols[-1])],
            from_z_m=float(z[start]), to_z_m=float(z[i]),
            min_edge_drop_m=drops[-1], d8_edge_count=len(path)-1,
            length_m=lengths[-1], stream_order=int(stream_order[start]),
            start_accum_cells=int(marine[start]), end_accum_cells=int(marine[last_land]),
            end_contributing_km2=float(marine[last_land])*d*d/1e6,
        ))
    if edges_emitted != len(channel_cells):
        raise RuntimeError('channel edge export does not match the D8 network')
    for i in np.concatenate((starts, outlets)):
        row, col = divmod(int(i), ncol)
        layer = stream_node(i)
        features.append(make_feature(
            Point(coords(i)), layer, id=nid(i), outlet_id=oid(mouth[i]),
            row=row, col=col, incoming_reaches=int(indegree[i]), elevation_m=float(z[i]),
        ))
    qa = dict(channel_cells=int(len(channel_cells)), channel_d8_edges=edges_emitted,
              channel_reaches=int(len(starts)), channel_components=int(len(outlets)),
              channel_sources=int(np.count_nonzero(indegree[starts] == 0)),
              channel_confluences=int(np.count_nonzero(indegree[starts] > 1)),
              channel_ocean_outlets=int(len(outlets)),
              channel_total_length_km=math.fsum(lengths)/1000,
              channel_min_edge_drop_m=min(drops, default=None),
              channel_max_strahler_order=int(stream_order.max(initial=0)))
    return features, channel.reshape(dry_land.shape), qa


def build_hydro(z, land, ocean, *, return_audit=False, channel_area_km2=.25,
                lake_min_area_m2=30000., lake_min_depth_m=1.):
    """Return (conditioned_elevation float32, dry_land bool, features, QA dict).

    Uses stage1.D / stage1.TX (EPSG:3310). Input elevations (metres) must be
    finite, and masks must match the grid. Dry land is every non-ocean pixel
    outside a certified lake; uncertified input interior gaps revert to land.
    The selected river DAG has no lake paths, and its reaches meet at actual
    D8 source/confluence/ocean cell centers. Lake surfaces and storage describe
    the exact unperturbed spill rather than the epsilon-graded routing DEM.

    If return_audit=True, append a dict of arrays for optional grid export:
      flow_direction uint8: ESRI D8 codes above; 0 at ocean terminals.
      flow_accumulation uint32: non-ocean upstream cells including self;
          ocean cells count arrivals, not themselves; lakes still follow D8.
      marine_accumulation uint32: same count, conditioned on a lake-free
          dry route to ocean; this is the accumulation used to select rivers.
      lake_id int32: 0 outside certified lakes, otherwise GeoJSON lake_id.
      spill_elevation float32: exact, non-epsilon ocean minimax spill surface.
      channel_mask uint8: 1 for each selected river dry cell with a D8 edge.
    """
    from stage1 import D, TX, feature

    z = np.asarray(z, dtype=np.float32)
    land = np.asarray(land, dtype=bool)
    ocean = np.asarray(ocean, dtype=bool)
    if (z.ndim != 2 or not z.size or z.shape != land.shape or z.shape != ocean.shape
            or not np.isfinite(z).all() or np.any(land & ocean) or z.size > 2**31-1):
        raise ValueError('need a finite 2-D DEM and matching disjoint land/ocean masks')
    if not ocean.any():
        raise ValueError('ocean mask must contain at least one outlet')
    for threshold in (channel_area_km2, lake_min_area_m2, lake_min_depth_m):
        if not math.isfinite(threshold) or threshold < 0:
            raise ValueError('hydrology thresholds must be finite and nonnegative')
    min_cells = max(1, math.ceil(channel_area_km2 * 1e6 / (D*D)))
    spill, conditioned = _priority_flood(z, ocean)
    dry_land, lake_ids, lakes, depth, depression_count = _lakes(
        z, spill, land, ocean, D, TX, feature, lake_min_area_m2, lake_min_depth_m)
    code, recv, order = _d8_flow(conditioned, ocean, D)
    total, marine, mouth = _accumulate(recv, order, dry_land, ocean)
    rivers, channel, channel_qa = _river_features(
        conditioned, dry_land, ocean, recv, marine, mouth, order, D, TX, feature, min_cells)
    epsilon = conditioned.astype(np.float64) - spill
    is_lake = lake_ids > 0
    qa = dict(
        method='ocean priority flood (exact minimax spill + float32 ULP gradient); steepest D8',
        lake_min_area_m2=lake_min_area_m2, lake_min_depth_m=lake_min_depth_m,
        channel_threshold_cells=min_cells, channel_threshold_km2=min_cells*D*D/1e6,
        depression_components=depression_count, exact_filled_cells=int(np.count_nonzero(depth > 0)),
        exact_max_fill_m=float(depth.max()), max_epsilon_raise_m=float(epsilon.max()),
        ocean_elevations_unchanged=bool(np.array_equal(conditioned[ocean], z[ocean])),
        dry_land_km2=int(dry_land.sum())*D*D/1e6, lake_count=len(lakes),
        lake_area_km2=int(is_lake.sum())*D*D/1e6,
        lake_storage_m3=float(depth[is_lake].sum()*D*D),
        recategorized_interior_gap_cells=int(np.count_nonzero(dry_land & ~land)),
        strictly_descending_d8_non_ocean_cells=len(order),
        d8_ocean_arrivals=int(total[ocean.ravel()].sum()),
        lake_free_dry_cells=int(np.count_nonzero(dry_land.ravel() & (mouth >= 0))),
        dry_cells_routed_via_lake=int(np.count_nonzero(dry_land.ravel() & (mouth < 0))),
        **channel_qa,
    )
    result = conditioned, dry_land, lakes + rivers, qa
    if not return_audit:
        return result
    audit = dict(flow_direction=code, flow_accumulation=total.reshape(z.shape),
                 marine_accumulation=marine.reshape(z.shape), lake_id=lake_ids,
                 spill_elevation=spill, channel_mask=channel.astype(np.uint8))
    return (*result, audit)

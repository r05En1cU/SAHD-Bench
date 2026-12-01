"""Stage 2 conceptual vertical alignments, not roadway surveys or construction design.

Only snapped chain endpoints are shared: a crossing in plan is not automatically
an intersection. Inside each chain, keep every input vertex and add stations no
more than 8 m apart (for the 16 m Stage 1 raster), with cuts at cell boundaries
for raster water classification. Do not move or drop the input XYs.
"""

from collections import Counter, defaultdict
from heapq import heapify, heappop, heappush
from math import ceil, floor, hypot, isfinite
from os import PathLike

import numpy as np


GRADE_LIMIT_PCT = {
    "Interstate": 7.0,
    "US Highway": 8.0,
    "State Route": 10.0,
    "County Road": 13.0,
    "Local": 20.0,
}
CUT_TUNNEL_M = 12.0
FILL_VIADUCT_M = 8.0
WATER_DECK_TARGET_M = 5.0
# Stage 1's from_origin(X0, Y0+H, D, D), without importing its source stack.
_STAGE1_AFFINE = (16.0, 0.0, -280000.0, 0.0, -16.0, -117200.0)
_EPS_M = 1e-8
_GRADE_TOL_PCT = 1e-7
_HINTS = {"bridge", "viaduct", "tunnel", "ramp"}


def _read_grid(dem, dry, transform):
    if isinstance(dem, (str, PathLike)):
        import rasterio

        with rasterio.open(dem) as ds:
            return _read_grid(ds, dry, transform)
    if hasattr(dem, "read") and hasattr(dem, "transform"):
        if dem.crs is None or dem.crs.to_epsg() != 3310:
            raise ValueError("terrain raster must use EPSG:3310")
        transform = dem.transform if transform is None else transform
        dem = dem.read(1, masked=True)
    if np.ma.isMaskedArray(dem) and np.ma.getmaskarray(dem).any():
        raise ValueError("terrain raster has nodata; provide the finite Stage 1 DEM")
    z = np.asarray(dem, dtype=np.float64)
    land = np.asarray(dry, dtype=bool)
    if z.ndim != 2 or not z.size or land.shape != z.shape or not np.isfinite(z).all():
        raise ValueError("dem and dry must share a nonempty 2-D grid with finite elevations")
    a, b, c, d, e, f = (_STAGE1_AFFINE if transform is None else tuple(transform)[:6])
    if not (all(map(isfinite, (a, b, c, d, e, f))) and a > 0 and b == d == 0 and e == -a):
        raise ValueError("dem transform must be a square, north-up EPSG:3310 affine")
    return z, land, (a, c, f)


def _node_key(xy):
    """Same 0.1 m XY endpoint keys as the topology. Do not merge interiors."""
    return tuple(round(float(v), 1) for v in xy)


def _dense_chain(xy, cr, spacing):
    """Station input vertices, regular subdivisions and every raster-cell crossing."""
    points, stations, shape_indices = [xy[0]], [0.0], [0]
    for i, delta in enumerate(np.diff(xy, axis=0)):
        length = hypot(*delta)
        if length:
            split = ceil(length / spacing)
            cuts = list(np.arange(1, split, dtype=float) / split)
            for left, right in zip(cr[i], cr[i + 1]):
                if left != right:
                    low, high = sorted((left, right))
                    cuts.extend((cut - left) / (right - left)
                                for cut in range(floor(low) + 1, ceil(high)))
            offset = stations[-1]
            last_cut_m = 0.0
            for t in sorted(cuts):
                s = t * length
                if s - last_cut_m > _EPS_M and length - s > _EPS_M:
                    points.append(xy[i] + t * delta)
                    stations.append(offset + s)
                    last_cut_m = s
            points.append(xy[i + 1])
            stations.append(offset + length)
        shape_indices.append(len(stations) - 1)
    return np.asarray(points), np.asarray(stations), np.asarray(shape_indices, dtype=int)


def _cr(points, pixels):
    size, x_left, y_top = pixels
    return np.column_stack(((points[:, 0] - x_left) / size, (y_top - points[:, 1]) / size))


def _cells(cr, grid):
    nr, nc = grid.shape
    c = np.clip(np.floor(cr[:, 0]).astype(int), 0, nc - 1)
    r = np.clip(np.floor(cr[:, 1]).astype(int), 0, nr - 1)
    return r, c


def _terrain_at(cr, z, land):
    """Bilinear dry terrain; mask/renormalize wet neighbors at shorelines."""
    nr, nc = z.shape
    c = np.clip(cr[:, 0] - 0.5, 0, nc - 1)
    r = np.clip(cr[:, 1] - 0.5, 0, nr - 1)
    c0, r0 = c.astype(int), r.astype(int)
    c1, r1 = np.minimum(c0 + 1, nc - 1), np.minimum(r0 + 1, nr - 1)
    u, v = c - c0, r - r0
    numerator = np.zeros_like(u)
    denominator = np.zeros_like(u)
    for rr, cc, weight in ((r0, c0, (1 - u) * (1 - v)), (r0, c1, u * (1 - v)),
                           (r1, c0, (1 - u) * v), (r1, c1, u * v)):
        w = np.where(land[rr, cc], weight, 0)
        numerator += w * z[rr, cc]
        denominator += w
    return np.divide(numerator, denominator, out=np.full_like(u, np.nan), where=denominator > 0)


def _lower_envelope(values, adjacency):
    """min_j(values[j] + shortest allowed elevation change from j to i)."""
    out = values.tolist()
    pq = [(x, i) for i, x in enumerate(out) if isfinite(x)]
    heapify(pq)
    while pq:
        x, i = heappop(pq)
        if out[i] != x:
            continue
        for j, allowance in adjacency[i]:
            maybe = x + allowance
            if maybe < out[j]:
                out[j] = maybe
                heappush(pq, (maybe, j))
    return np.asarray(out)


def _station_weights(interval_lengths):
    """Trapezoidal length weights; extra sampling does not add terrain pull."""
    weights = np.r_[0.5 * interval_lengths, 0.0]
    weights[1:] += weights[:-1].copy()
    return weights


def _terrain_fit(target, weight, floor_z, graph_edges):
    """Sparse ADMM for length-weighted, asymmetric Huber residuals.

    Split station elevations x from two projected copies: p=x (robust terrain
    fit and bridge floor) and d=B x (signed grades clipped to distance-specific
    grade bounds). Factor the same sparse, positive definite system once.
    """
    if not graph_edges:
        return np.maximum(target, floor_z), 0
    from scipy.sparse import coo_matrix
    from scipy.sparse.linalg import splu

    n = len(target)
    a, b, limits, ds = np.asarray(graph_edges, dtype=float).T
    a, b = a.astype(np.intp), b.astype(np.intp)
    # Increasing short-section equality penalty helps the urban graph without
    # giving very short sections any additional influence on the objective.
    rho_diff = 80.0 * np.clip(5.0 / ds, 1, 12)
    diag = np.arange(n)
    rho_node = np.clip(weight, 0.4, 2.5)
    matrix = coo_matrix((np.concatenate((rho_node, rho_diff, rho_diff, -rho_diff, -rho_diff)),
                         (np.concatenate((diag, a, b, a, b)), np.concatenate((diag, a, b, b, a)))),
                        shape=(n, n)).tocsc()
    solve = splu(matrix, permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=0).solve
    p = np.maximum(target, floor_z)
    d = np.clip(p[b] - p[a], -limits, limits)
    u, v = np.zeros_like(p), np.zeros_like(d)
    ratio = weight / rho_node
    inv_scale = 1.0 / (1.0 + ratio)
    # Once a cut or fill is several metres deep, its additional pull is
    # linear rather than quadratic, preventing outliers raising a district.
    # Penalize crossing the dry engineering thresholds, with a 1 m design
    # margin, but still give extreme deviations only bounded influence.
    h_cut, h_fill = 5.0, 5.0
    cut_screen, fill_screen = 1.0 - CUT_TUNNEL_M, FILL_VIADUCT_M - 1.0
    extra_cut, extra_fill = 4.0, 6.0
    for iteration in range(1, 221):
        weighted = rho_diff * (d - v)
        rhs = rho_node * (p - u) + (np.bincount(b, weighted, minlength=n)
                                     - np.bincount(a, weighted, minlength=n))
        x = solve(rhs)
        bx = x[b] - x[a]
        hx, hd = 1.6 * x - 0.6 * p, 1.6 * bx - 0.6 * d
        shifted = hx + u - target
        quadratic = shifted * inv_scale
        prox = np.where(quadratic < -h_cut, shifted + h_cut * ratio,
                        np.where(quadratic > h_fill, shifted - h_fill * ratio, quadratic))
        # Proximal operator for the added one-sided linear screening costs.
        # Both breakpoints are past the Huber shoulders, where the prox is affine.
        prox = np.where(prox < cut_screen, np.minimum(cut_screen, shifted + (h_cut + extra_cut) * ratio),
                        np.where(prox > fill_screen,
                                 np.maximum(fill_screen, shifted - (h_fill + extra_fill) * ratio), prox))
        p_new = np.maximum(target + prox, floor_z)
        d_new = np.clip(hd + v, -limits, limits)
        u += hx - p_new
        v += hd - d_new
        # Early break only when both the station movement and sampled grade
        # residual are small. Final exact graph repair does not rely on this.
        done = (iteration >= 60 and iteration % 10 == 0
                and np.max(np.abs(p_new - p)) < 0.003
                and np.max(np.abs(p_new[b] - p_new[a]) - limits) < 0.02)
        p, d = p_new, d_new
        if done:
            break
    return p, iteration


def _water_stations(section_water):
    z = np.full(section_water.size + 1, -np.inf)
    z[:-1] = section_water
    np.maximum(z[1:], section_water, out=z[1:])
    return z


def _hint(edge):
    hint = str(edge.get("structure_hint", edge.get("structure", "")) or "").strip().lower()
    return hint if hint in _HINTS else ""


def _spans(station, water, earthwork, hint):
    def dry_status(deviation):
        if deviation < -CUT_TUNNEL_M:
            return "tunnel", "concept_excess_cut"
        if deviation > FILL_VIADUCT_M:
            return "viaduct", "concept_excess_fill"
        if hint:
            return hint, "input_hint_unverified"
        return "at-grade", "concept_earthwork_within_screening_thresholds"

    spans = []

    def append(start, end, status):
        structure, basis = status
        if end <= start:
            return
        if spans and status == (spans[-1]["structure"], spans[-1]["basis"]):
            spans[-1]["end_m"] = float(end)
        else:
            spans.append(dict(start_m=float(start), end_m=float(end), structure=structure, basis=basis))

    for i, wet in enumerate(water):
        start, end = station[i : i + 2]
        if wet:
            # An input tunnel crossing water lacks bathymetry and cover data.
            status = ("tunnel", "input_hint_water_cover_unverified") if hint == "tunnel" else (
                "bridge", "stage1_raster_water_crossing")
            append(start, end, status)
            continue
        a, b = earthwork[i : i + 2]
        cuts = [start, end]
        # Interpolate the sampled earthwork locally to place treatment limits.
        # This also represents both treatments when a short interval spans cut and fill.
        for threshold in (-CUT_TUNNEL_M, FILL_VIADUCT_M):
            if min(a, b) < threshold < max(a, b):
                cuts.append(start + (threshold - a) / (b - a) * (end - start))
        cuts.sort()
        for s, t in zip(cuts, cuts[1:]):
            deviation = a + (b - a) * ((s + t) / 2 - start) / (end - start)
            append(s, t, dry_status(deviation))
    return spans


def add_profiles(edges, dem, dry, *, transform=None):
    """Add shared-node, grade-limited design profiles in place; return JSON-safe QA.

    edges: iterable of mutable dicts with original coords (EPSG:3310 XY), class
      (one of GRADE_LIMIT_PCT), optional structure_hint (bridge, tunnel, ramp,
      empty, or viaduct). A legacy structure field is only a fallback hint.
    dem: Stage 1 conditioned dem.tif elevation array; a matching rasterio
      dataset or file path also works. Arrays use the Stage 1 affine unless
      transform is supplied (six Affine-order values or an Affine).
    dry: same-grid land mask; False for Stage 1 ocean or certified lake.
      Rivers narrower than the grid or not masked as water are not resolved.

    e['z_m'] aligns with the unchanged input e['coords']. Dense e['profile']
    has station_m, terrain_z_m (None when no dry-cell support),
    water_surface_z_m (None when not adjacent to a water interval), z_m,
    vertex_indices into those arrays, and a signed grade_pct per interval.
    Each interval is linear in cumulative horizontal chain distance.
    e['structure_spans'] covers the chain and has station limits and basis.
    e['structure'] is the only non-at-grade type, 'mixed' if there are several,
    or 'at-grade' otherwise. These are concept candidates, not evidence of
    historical structures, demonstrated constructability, or navigation clearance.
    """
    z, land, pixels = _read_grid(dem, dry, transform)
    step = pixels[0] / 2
    nodes, adjacency, weighted_targets, objective_weights, wet_bounds = {}, [], [], [], []
    records, graph_edges = [], []

    def add_node():
        n = len(adjacency)
        adjacency.append([])
        weighted_targets.append(0.0)
        objective_weights.append(0.0)
        wet_bounds.append(-np.inf)
        return n

    def endpoint(xy):
        key = _node_key(xy)
        if key not in nodes:
            nodes[key] = add_node()
        return nodes[key]

    for index, edge in enumerate(edges):
        label = edge.get("id", index)
        kind = edge.get("class")
        if kind not in GRADE_LIMIT_PCT:
            raise ValueError(f"edge {label}: unknown road class {kind!r}")
        limit = GRADE_LIMIT_PCT[kind]
        hint = _hint(edge)
        xy = np.asarray(edge["coords"], dtype=float)
        if xy.ndim != 2 or xy.shape[1:] != (2,) or len(xy) < 2 or not np.isfinite(xy).all():
            raise ValueError(f"edge {label}: coords must be finite EPSG:3310 XY pairs")
        src_cr = _cr(xy, pixels)
        if (np.any(src_cr < -_EPS_M) or
                np.any(src_cr > np.array(z.shape[::-1]) + _EPS_M)):
            raise ValueError(f"edge {label}: coords outside the supplied DEM coverage")
        points, station, shape_indices = _dense_chain(xy, src_cr, step)
        lengths = np.diff(station)
        if not lengths.size or np.any(lengths <= 0):
            raise ValueError(f"edge {label}: zero-length or numerically unresolved chain")
        cr = _cr(points, pixels)
        terrain = _terrain_at(cr, z, land)
        r, c = _cells((cr[:-1] + cr[1:]) / 2, z)
        water = ~land[r, c]
        # Conditioned Stage 1 lake pixels approximate lake level; negative
        # marine pixels are seabed proxies and zero is the design sea datum.
        water_levels = np.where(water, np.maximum(0.0, z[r, c]), -np.inf)
        near_water = _water_stations(water_levels)
        indices = np.array([endpoint(points[0]), *(add_node() for _ in points[1:-1]),
                            endpoint(points[-1])], dtype=int)
        dry_weights = _station_weights(lengths * ~water) / step
        wet_weights = _station_weights(lengths * water) * (0.02 / step)
        for n, ground, surface, wd, ww in zip(indices, terrain, near_water, dry_weights, wet_weights):
            if wd:
                if not isfinite(ground):
                    raise ValueError(f"edge {label}: dry station has no finite terrain reference")
                weighted_targets[n] += float(wd * ground)
                objective_weights[n] += float(wd)
            if ww:
                # Wet stations are weakly attracted to a nominal deck, not the
                # bathymetric/void elevation. The floor itself is non-negotiable.
                design_offset = 0.0 if hint == "tunnel" else WATER_DECK_TARGET_M
                weighted_targets[n] += float(ww * (surface + design_offset))
                objective_weights[n] += float(ww)
            if hint != "tunnel" and isfinite(surface):
                wet_bounds[n] = max(wet_bounds[n], float(surface + WATER_DECK_TARGET_M))
        # Leave a small allowance margin so subtracting elevations cannot
        # create a numerical grade exceedance on nearly coincident vertices.
        weights = np.maximum(0.0, lengths * (limit / 100) - _EPS_M)
        ids = indices.tolist()
        for u, v, delta, ds in zip(ids, ids[1:], weights.tolist(), lengths.tolist()):
            if u != v:
                adjacency[u].append((v, delta))
                adjacency[v].append((u, delta))
                graph_edges.append((u, v, delta, ds))
        records.append((edge, kind, limit, hint, xy, station, shape_indices, terrain,
                        water, water_levels, near_water, indices, lengths))

    w = np.asarray(objective_weights)
    target = np.asarray(weighted_targets) / w
    water_floor = -_lower_envelope(-np.asarray(wet_bounds), adjacency)
    near_fit, fitter_iterations = _terrain_fit(target, w, water_floor, graph_edges)
    # Repair the local optimizer's small remaining feasibility residuals in
    # graph distance, not those of the original DEM. The midpoint of the two
    # envelopes is exactly compatible with all grade limits. The wet deck
    # floor is itself grade-compatible, so taking the max preserves grades.
    upper = _lower_envelope(near_fit, adjacency)
    lower = -_lower_envelope(-near_fit, adjacency)
    fitted = np.maximum((upper + lower) / 2, water_floor)
    repair_max_m = float(np.abs(fitted - near_fit).max(initial=0.0))

    by_class = {kind: dict(edges=0, length_m=0.0, max_grade_pct=0.0,
                          terrain_over_limit_edges=0) for kind in GRADE_LIMIT_PCT}
    endpoint_heights = defaultdict(list)
    counts, length_by_structure = Counter(), defaultdict(float)
    summary = dict(edges=len(records), original_vertices=0, profile_stations=0,
                   profile_intervals=0, length_m=0.0, max_grade_pct=0.0,
                   max_vertex_grade_pct=0.0, max_terrain_grade_pct=0.0,
                   grade_violations=0, vertex_grade_violations=0, water_crossing_edges=0,
                   bridge_deck_target_shortfalls=0, water_tunnel_review_edges=0,
                   max_cut_m=0.0, max_fill_m=0.0)
    min_water_clearance = None
    for (edge, kind, limit, hint, xy, station, shape_indices, terrain, water, water_levels,
         near_water, indices, lengths) in records:
        aligned = fitted[indices]
        original_z = aligned[shape_indices]
        graded = np.diff(aligned) / lengths * 100
        src_len = np.hypot(*np.diff(xy, axis=0).T)
        src_dz = np.diff(original_z)
        chord_grade = 100 * np.abs(np.divide(src_dz, src_len, out=np.zeros_like(src_dz), where=src_len > 0))
        max_grade = float(np.abs(graded).max())
        max_chord = float(chord_grade.max())
        # Only dry terrain contributes cut/fill quantities. Water spans have a
        # different surface reference; no bathymetry or dredging is implied.
        dry_intervals = ~water
        earthwork = aligned - terrain
        raw_grade_dry = np.abs(np.diff(terrain)[dry_intervals] / lengths[dry_intervals] * 100)
        earthwork_dry = np.concatenate((earthwork[:-1][dry_intervals], earthwork[1:][dry_intervals]))
        if not np.isfinite(earthwork_dry).all():
            raise RuntimeError("dry interval lacks dry-cell ground support")
        max_cut = float(np.maximum(0.0, -earthwork_dry.min(initial=0.0)))
        max_fill = float(earthwork_dry.max(initial=0.0))
        terrain_grade = float(raw_grade_dry.max(initial=0.0))
        spans = _spans(station, water, earthwork, hint)
        non_grade_types = {s["structure"] for s in spans} - {"at-grade"}
        structure = (next(iter(non_grade_types), "at-grade") if len(non_grade_types) <= 1
                     else "mixed")
        wet_tunnel = bool(water.any() and hint == "tunnel")
        edge_deck_min = None
        if water.any() and not wet_tunnel:
            clearances = np.minimum(aligned[:-1], aligned[1:])[water] - water_levels[water]
            edge_deck_min = float(clearances.min())
            summary["bridge_deck_target_shortfalls"] += int(
                np.count_nonzero(clearances < WATER_DECK_TARGET_M - _EPS_M))
            if min_water_clearance is None or edge_deck_min < min_water_clearance:
                min_water_clearance = edge_deck_min
        edge.update(
            z_m=original_z.tolist(),
            profile=dict(station_m=station.tolist(), z_m=aligned.tolist(),
                         terrain_z_m=[float(h) if isfinite(h) else None for h in terrain],
                         vertex_indices=shape_indices.tolist(),
                         water_surface_z_m=[float(h) if isfinite(h) else None for h in near_water],
                         grade_pct=graded.tolist()),
            grade_limit_pct=limit, max_grade_pct=max_grade,
            max_vertex_grade_pct=max_chord, terrain_max_grade_pct=terrain_grade,
            max_cut_m=max_cut, max_fill_m=max_fill,
            structure_hint=hint, structure=structure, structure_spans=spans,
            min_bridge_deck_above_water_m=edge_deck_min,
            profile_status=("concept_design_water_tunnel_needs_review" if wet_tunnel
                            else "concept_design_not_surveyed"),
        )
        for xy_end, elev in ((xy[0], edge["z_m"][0]), (xy[-1], edge["z_m"][-1])):
            endpoint_heights[_node_key(xy_end)].append(elev)
        for span in spans:
            length_by_structure[span["structure"]] += span["end_m"] - span["start_m"]
        counts[structure] += 1
        stats = by_class[kind]
        stats["edges"] += 1
        stats["length_m"] += float(station[-1])
        stats["max_grade_pct"] = max(stats["max_grade_pct"], max_grade)
        stats["terrain_over_limit_edges"] += int(terrain_grade > limit + _GRADE_TOL_PCT)
        summary["original_vertices"] += len(xy)
        summary["profile_stations"] += len(station)
        summary["profile_intervals"] += len(lengths)
        summary["length_m"] += float(station[-1])
        summary["max_grade_pct"] = max(summary["max_grade_pct"], max_grade)
        summary["max_vertex_grade_pct"] = max(summary["max_vertex_grade_pct"], max_chord)
        summary["max_terrain_grade_pct"] = max(summary["max_terrain_grade_pct"], terrain_grade)
        summary["max_cut_m"] = max(summary["max_cut_m"], max_cut)
        summary["max_fill_m"] = max(summary["max_fill_m"], max_fill)
        summary["grade_violations"] += int(np.count_nonzero(np.abs(graded) > limit + _GRADE_TOL_PCT))
        summary["vertex_grade_violations"] += int(np.count_nonzero(chord_grade > limit + _GRADE_TOL_PCT))
        summary["water_crossing_edges"] += int(water.any())
        summary["water_tunnel_review_edges"] += int(wet_tunnel)

    shared = [v for v in endpoint_heights.values() if len(v) > 1]
    summary.update(
        method="length-weighted asymmetric Huber terrain ADMM; exact network grade repair and wet deck floor",
        terrain_fit_iterations=fitter_iterations, max_grade_repair_m=repair_max_m,
        status="conceptual_grade_check_only_not_surveyed",
        terrain_source="Stage 1 dem.tif and Stage 1 dry mask (when run with Stage 1 inputs)",
        raster_cell_m=pixels[0], target_max_station_interval_m=step,
        node_key_precision_m=0.1, endpoint_nodes=len(endpoint_heights), shared_endpoint_nodes=len(shared),
        max_shared_endpoint_jump_m=max((max(zs) - min(zs) for zs in shared), default=0.0),
        grade_limits_pct=GRADE_LIMIT_PCT.copy(), grade_check_tolerance_pct=_GRADE_TOL_PCT,
        concept_cut_tunnel_threshold_m=CUT_TUNNEL_M, concept_fill_viaduct_threshold_m=FILL_VIADUCT_M,
        conceptual_min_road_surface_above_water_m=WATER_DECK_TARGET_M,
        min_bridge_deck_above_water_m=min_water_clearance,
        by_class=by_class, edges_by_structure=dict(counts), length_m_by_structure=dict(length_by_structure),
    )
    if (summary["grade_violations"] or summary["vertex_grade_violations"] or
            summary["max_shared_endpoint_jump_m"] or summary["bridge_deck_target_shortfalls"]):
        raise RuntimeError(f"grade manifold QA failed: {summary}")
    return summary

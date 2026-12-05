"""Small data files for the interactive website (site/data/), built from the pipeline results.

  wards.geojson     simplified ward boundaries with every ward measure attached (for the map)
  wards.csv         one row per ward: census traits and request rates (for charts and the ward explorer)
  monthly.csv       requests per month, city-wide, by group (for the seasonal chart)
  top_types.csv     the five most common request types per ward and group, 2024-2025

Boundaries: City of Toronto, City Wards (25-ward model), Open Government Licence - Toronto. They are simplified
(Douglas-Peucker, about 25 m) so the map loads fast.
"""
import json
import math
import pathlib

import pandas as pd

RAW = pathlib.Path("data/raw")
SITE = pathlib.Path("site/data")
TOL = 0.00025  # degrees, about 25 m


def simplify(points, tol=TOL):
    """Douglas-Peucker on a list of [lon, lat]; keeps the first and last point."""
    if len(points) < 3:
        return points
    (x1, y1), (x2, y2) = points[0], points[-1]
    dx, dy = x2 - x1, y2 - y1
    norm = math.hypot(dx, dy)
    dmax, idx = 0.0, 0
    for i in range(1, len(points) - 1):
        x0, y0 = points[i]
        if norm == 0:  # closed ring: first and last point coincide, so measure distance to that point
            d = math.hypot(x0 - x1, y0 - y1)
        else:
            d = abs(dy * x0 - dx * y0 + x2 * y1 - y2 * x1) / norm
        if d > dmax:
            dmax, idx = d, i
    if dmax > tol:
        left = simplify(points[: idx + 1], tol)
        right = simplify(points[idx:], tol)
        return left[:-1] + right
    return [points[0], points[-1]]


def signed_area(ring):
    return sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(ring, ring[1:])) / 2


def simplify_ring(ring, exterior):
    out = simplify(ring)
    if len(out) < 4:  # keep rings valid
        out = ring[:: max(1, len(ring) // 4)] + [ring[0]]
    out = [[round(x, 5), round(y, 5)] for x, y in out]
    # D3 (used by the website's maps) wants exterior rings clockwise and holes counter-clockwise,
    # the opposite of the GeoJSON standard; otherwise it fills the whole globe except the ward.
    clockwise = signed_area(out) < 0
    if clockwise != exterior:
        out.reverse()
    return out


def main(con):
    SITE.mkdir(parents=True, exist_ok=True)
    ws = pd.read_csv("outputs/ward_summary.csv")

    gj = json.loads(next(RAW.glob("city-wards-data-4326.geojson")).read_text(encoding="utf-8"))
    features = []
    for f in gj["features"]:
        ward = int(f["properties"]["AREA_SHORT_CODE"])
        geom = f["geometry"]
        polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        polys = [[simplify_ring(r, exterior=(i == 0)) for i, r in enumerate(poly)] for poly in polys]
        props = {k: (None if pd.isna(v) else v) for k, v in ws[ws.ward == ward].iloc[0].to_dict().items()}
        features.append({"type": "Feature", "properties": props,
                         "geometry": {"type": "MultiPolygon", "coordinates": polys}})
    (SITE / "wards.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": features},
                                                   separators=(",", ":"), ensure_ascii=False), encoding="utf-8")

    ws.to_csv(SITE / "wards.csv", index=False)

    con.sql("""
        SELECT make_date(r.year, r.month, 1) AS month, g.grp, count(*) AS n_requests
        FROM requests r JOIN request_groups g USING (division, section, request_type)
        GROUP BY ALL ORDER BY 1, 2
    """).df().to_csv(SITE / "monthly.csv", index=False)

    con.sql("""
        WITH t AS (
            SELECT r.ward, g.grp, r.request_type, count(*) AS n
            FROM requests r JOIN request_groups g USING (division, section, request_type)
            WHERE r.year IN (2024, 2025) AND r.ward BETWEEN 1 AND 25
            GROUP BY ALL
        )
        SELECT ward, grp, request_type, n
        FROM t
        QUALIFY row_number() OVER (PARTITION BY ward, grp ORDER BY n DESC) <= 5
        ORDER BY ward, grp, n DESC
    """).df().to_csv(SITE / "top_types.csv", index=False)

    sizes = {p.name: p.stat().st_size for p in SITE.iterdir()}
    print("site data:", sizes)

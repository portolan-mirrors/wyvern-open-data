#!/usr/bin/env python3
"""The footprint tiles are a visual asset, and footprints.parquet matches its metadata.

- each collection has one PMTiles asset, with the visual role, at the
  rel:pmtiles link's href: a data browser draws assets, never links
- each collection has the GeoParquet those tiles render as a data asset
  (PORTO-FMT-062), and its table:columns are tools/build.py's
  FOOTPRINT_COLUMNS plus geometry and bbox, in order
- tools/build.py's write_footprints_parquet, run on synthetic items, writes
  one row per item, keeps a null cloud cover, and writes a bbox column that
  equals each footprint's bounds and that the `geo` covering names

The writer half needs pyarrow and shapely and skips without them.

Run: python3 tests/test_footprints.py
"""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "catalog"
sys.path.insert(0, str(ROOT / "tools"))
errors: list[str] = []

ARROW_TO_TABLE = {"string": "string", "int32": "int32", "float64": "double", "timestamp": "timestamp", "list": "array"}

try:
    import build
except ImportError as exc:  # build.py imports only the standard library at top level
    print(f"error  cannot import tools/build.py: {exc}")
    raise SystemExit(1)

expected_columns = [(n, ARROW_TO_TABLE[t]) for n, t in build.FOOTPRINT_COLUMNS.items()]
expected_columns += [("geometry", "geometry"), ("bbox", "struct")]

for cid in ("l2a", "l1b"):
    collection = json.loads((CATALOG / cid / "collection.json").read_text())
    links = [ln["href"] for ln in collection["links"] if ln.get("rel") == "pmtiles"]
    tiles = [a for a in collection["assets"].values() if a.get("type") == "application/vnd.pmtiles"]
    if len(links) != 1 or [a["href"] for a in tiles] != links:
        errors.append(f"{cid}: expected one rel:pmtiles link and one PMTiles asset at the same href")
    elif "visual" not in tiles[0].get("roles", []):
        errors.append(f"{cid}: the PMTiles asset has no visual role")
    data = collection["assets"].get("footprints", {})
    if data.get("href") != "./footprints.parquet" or "data" not in data.get("roles", []):
        errors.append(f"{cid}: no footprints.parquet data asset")
        continue
    declared = [(c["name"], c["type"]) for c in data.get("table:columns", [])]
    if declared != expected_columns:
        errors.append(f"{cid}: table:columns {declared} differ from FOOTPRINT_COLUMNS {expected_columns}")

try:
    import pyarrow.parquet as pq
    from shapely.geometry import shape
except ImportError:
    print("note: pyarrow or shapely is not installed; write_footprints_parquet not exercised")
else:
    def item(i, cloud):
        x = float(i)
        return {
            "id": f"scene-{i}",
            "geometry": {"type": "Polygon", "coordinates": [[[x, 0], [x + 1, 0], [x + 1, 2], [x, 2], [x, 0]]]},
            "properties": {"datetime": f"2024-0{i + 1}-01T00:00:00Z", "platform": "Dragonette-001",
                           "eo:cloud_cover": cloud, "view:off_nadir": 1.234, "keywords": ["a", "b"]},
            "assets": {"data": {"bands": [{}] * 23}},
        }

    items = [item(2, None), item(1, 5.0), item(3, 12.5)]
    with tempfile.TemporaryDirectory() as tmp:
        build.write_footprints_parquet(Path(tmp), items)
        table = pq.read_table(Path(tmp) / "footprints.parquet")
    rows = table.to_pylist()
    geo = json.loads(table.schema.metadata[b"geo"])
    if len(rows) != len(items):
        errors.append(f"writer: {len(rows)} rows for {len(items)} items")
    if [r["id"] for r in rows] != ["scene-1", "scene-2", "scene-3"]:
        errors.append(f"writer: rows not in datetime order: {[r['id'] for r in rows]}")
    if rows and (rows[0]["keywords"] != ["a", "b"] or rows[0]["datetime"].isoformat() != "2024-02-01T00:00:00+00:00"):
        errors.append(f"writer: keywords or datetime not typed: {rows[0]['keywords']!r} {rows[0]['datetime']!r}")
    if rows and rows[1]["eo:cloud_cover"] is not None:
        errors.append("writer: a missing cloud cover was not kept as null")
    bounds = {i["id"]: dict(zip(("xmin", "ymin", "xmax", "ymax"), shape(i["geometry"]).bounds)) for i in items}
    for r in rows:
        if r["bbox"] != bounds[r["id"]]:
            errors.append(f"writer: {r['id']} bbox {r['bbox']} is not its footprint's bounds")
    covering = geo["columns"]["geometry"].get("covering", {}).get("bbox", {})
    if any(path != ["bbox", k] for k, path in covering.items()) or len(covering) != 4:
        errors.append(f"writer: geo covering {covering} does not name the bbox column")
    if table.column_names != [n for n, _ in expected_columns]:
        errors.append(f"writer: columns {table.column_names} differ from {[n for n, _ in expected_columns]}")

if errors:
    for e in errors:
        print(f"error  {e}")
    raise SystemExit(1)
print("OK: the footprint tiles are a visual asset, and footprints.parquet matches its metadata")

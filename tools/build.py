#!/usr/bin/env python3
"""Build the generated part of the catalog from Wyvern's own STAC.

    python3 tools/build.py              # items for the ids collection.json lists
    python3 tools/build.py --refresh    # also take new upstream items, and
                                        # rewrite item links, extent, summaries
                                        # and updated in each collection.json
    python3 tools/build.py --refresh l2a  # the same, for the named collections
    python3 tools/build.py --no-data    # item JSON only (what CI runs); deletes stale
                                        # items.parquet, footprints.parquet and .pmtiles

Writes, under catalog/ and ignored by git:

- ``<collection>/<item id>/<item id>.json``: one mirror item per scene
- ``<collection>/items.parquet``: every item as stac-geoparquet
- ``<collection>/footprints.parquet``: the footprints and attributes the
  PMTiles draw, as GeoParquet (the data asset the PMTiles render).
- ``<collection>/footprints.pmtiles``: scene footprints and centres as
  vector tiles, for the styles in ``<collection>/styles/``

The tracked collection.json is the source of truth for which scenes the
mirror holds. Without --refresh a new upstream scene is reported and left out,
so a pull request build never changes because Wyvern added a scene. A scene
that the collection lists but upstream no longer serves fails the build.

Run it with a Python that has stac-geoparquet, for example the portolan-cli
tool environment: ``~/.local/share/uv/tools/portolan-cli/bin/python``.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import wyvern  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "catalog"
PUBLIC = "https://data.source.coop/portolan-mirrors/wyvern-open-data"

# Mirror collection id -> processing level it holds.
COLLECTIONS = {"l2a": "L2A", "l1b": "L1B"}

# Membership groups in the upstream tree that become item keywords. The year
# group is a property already (datetime), and l1b is the collection itself.
KEYWORD_GROUPS = ("application", "product-type")


def load(path: Path) -> dict:
    return json.loads(path.read_text())


def dump(path: Path, doc: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n")


def listed_ids(collection: dict) -> list[str]:
    return [
        link["href"].split("/")[1]
        for link in collection["links"]
        if link["rel"] == "item"
    ]


def keywords_for(membership: list[tuple[str, str]]) -> list[str]:
    words = {title for group, title in membership if group in KEYWORD_GROUPS}
    return sorted(words)


def scene_key(item_id: str) -> str:
    """The id without its level suffix, shared by a scene's L1B and L2A."""
    return item_id.rsplit("_", 1)[0]


def summaries(items: list[dict]) -> dict:
    props = [i["properties"] for i in items]

    def distinct(field):
        return sorted({p[field] for p in props if field in p})

    def span(field):
        values = [p[field] for p in props if field in p]
        return {"minimum": min(values), "maximum": max(values)}

    return {
        "constellation": distinct("constellation"),
        "platform": distinct("platform"),
        "instruments": sorted({i for p in props for i in p.get("instruments", [])}),
        "processing:level": distinct("processing:level"),
        "processing:version": distinct("processing:version"),
        "gsd": span("gsd"),
        "eo:cloud_cover": span("eo:cloud_cover"),
        "view:off_nadir": span("view:off_nadir"),
        "view:sun_elevation": span("view:sun_elevation"),
    }


def extent(items: list[dict]) -> dict:
    boxes = [i["bbox"] for i in items]
    starts = sorted(i["properties"].get("start_datetime") or i["properties"]["datetime"] for i in items)
    ends = sorted(i["properties"].get("end_datetime") or i["properties"]["datetime"] for i in items)
    return {
        "spatial": {
            "bbox": [[
                min(b[0] for b in boxes),
                min(b[1] for b in boxes),
                max(b[2] for b in boxes),
                max(b[3] for b in boxes),
            ]]
        },
        "temporal": {"interval": [[starts[0], ends[-1]]]},
    }


def item_link(item: dict) -> dict:
    p = item["properties"]
    return {
        "rel": "item",
        "href": f"./{item['id']}/{item['id']}.json",
        "type": "application/geo+json",
        "title": f"{p['platform']} {p['datetime'][:10]} {p['processing:level']}",
    }


def absolute_links(item: dict, collection_id: str) -> dict:
    """The item with its relative link hrefs resolved against its public URL.

    Item JSON keeps relative links. A row of items.parquet sits at another
    path, where the same relative hrefs would resolve wrongly, so the index
    carries absolute ones.
    """
    import urllib.parse

    base = f"{PUBLIC}/{collection_id}/{item['id']}/{item['id']}.json"
    out = dict(item)
    out["links"] = [
        {**link, "href": urllib.parse.urljoin(base, link["href"])}
        for link in item["links"]
    ]
    return out


def write_parquet(collection_dir: Path, collection_id: str, items: list[dict]) -> None:
    import stac_geoparquet.arrow

    rows = [absolute_links(i, collection_id) for i in items]
    ordered = sorted(rows, key=lambda i: (i["properties"]["datetime"], i["id"]))
    reader = stac_geoparquet.arrow.parse_stac_items_to_arrow(ordered)
    stac_geoparquet.arrow.to_parquet(reader.read_all(), collection_dir / "items.parquet")


# The columns of footprints.parquet, in order, with their Arrow types. The
# collection.json "footprints" asset documents them in table:columns.
# datetime is a UTC timestamp and keywords a list, as in items.parquet; the
# tiles carry both as strings, because vector tiles have no such types.
FOOTPRINT_COLUMNS = {
    "id": "string", "datetime": "timestamp", "year": "int32", "platform": "string", "band_count": "int32",
    "spectral_range": "string", "eo:cloud_cover": "float64", "view:off_nadir": "float64", "keywords": "list",
}


def write_footprints_parquet(collection_dir: Path, items: list[dict]) -> None:
    """footprints.parquet: the polygons and attributes footprints.pmtiles draws.

    The GeoParquet the PMTiles render (PORTO-FMT-062), one row per scene in
    the order of items.parquet: GeoParquet 1.1, WKB, with a bbox covering
    column.
    """
    import pyarrow as pa
    import pyarrow.parquet as pq
    from shapely.geometry import shape

    feats = [footprint_feature(i, i["geometry"]) for i in
             sorted(items, key=lambda i: (i["properties"]["datetime"], i["id"]))]
    geoms = [shape(f["geometry"]) for f in feats]
    arrow = {"timestamp": pa.timestamp("us", tz="UTC"), "list": pa.list_(pa.string())}

    def value(feat: dict, name: str, kind: str):
        v = feat["properties"].get(name)
        if kind == "timestamp":
            return dt.datetime.fromisoformat(v.replace("Z", "+00:00"))
        if kind == "list":
            return [k.strip() for k in v.split(",") if k.strip()] if v else []
        return v

    columns = {name: pa.array([value(f, name, kind) for f in feats], type=arrow.get(kind) or getattr(pa, kind)())
               for name, kind in FOOTPRINT_COLUMNS.items()}
    columns["geometry"] = pa.array([g.wkb for g in geoms], type=pa.binary())
    bounds = [g.bounds for g in geoms]
    columns["bbox"] = pa.StructArray.from_arrays(
        [pa.array([b[k] for b in bounds], type=pa.float64()) for k in range(4)],
        names=["xmin", "ymin", "xmax", "ymax"])
    extent = [min(b[0] for b in bounds), min(b[1] for b in bounds),
              max(b[2] for b in bounds), max(b[3] for b in bounds)] if bounds else []
    geo = {"version": "1.1.0", "primary_column": "geometry", "columns": {"geometry": {
        "encoding": "WKB", "geometry_types": sorted({g.geom_type for g in geoms}), "bbox": extent,
        "covering": {"bbox": {k: ["bbox", k] for k in ("xmin", "ymin", "xmax", "ymax")}}}}}
    table = pa.table(columns).replace_schema_metadata({"geo": json.dumps(geo)})
    pq.write_table(table, collection_dir / "footprints.parquet", compression="zstd")


def footprint_feature(item: dict, geometry: dict) -> dict:
    p = item["properties"]
    bands = len(item["assets"]["data"].get("bands", []))
    return {
        "type": "Feature",
        "geometry": geometry,
        "properties": {
            "id": item["id"],
            "datetime": p["datetime"],
            "year": int(p["datetime"][:4]),
            "platform": p["platform"],
            "band_count": bands,
            "spectral_range": "Extended VNIR" if bands == 31 else "Standard VNIR",
            "eo:cloud_cover": p.get("eo:cloud_cover"),
            "view:off_nadir": round(p.get("view:off_nadir", 0.0), 2),
            "keywords": ", ".join(p.get("keywords", [])),
        },
    }


def write_pmtiles(collection_dir: Path, collection_id: str, items: list[dict]) -> None:
    from shapely.geometry import mapping, shape

    if shutil.which("tippecanoe") is None:
        sys.exit("tippecanoe is not installed; rerun with --no-data")
    with tempfile.TemporaryDirectory() as tmp:
        polys = Path(tmp) / "footprints.geojsonl"
        points = Path(tmp) / "centres.geojsonl"
        with polys.open("w") as fp, points.open("w") as fc:
            for item in items:
                geom = shape(item["geometry"])
                fp.write(json.dumps(footprint_feature(item, item["geometry"])) + "\n")
                centre = mapping(geom.representative_point())
                fc.write(json.dumps(footprint_feature(item, centre)) + "\n")
        out = collection_dir / "footprints.pmtiles"
        subprocess.run(
            [
                "tippecanoe", "-o", str(out), "--force", "--quiet",
                "-Z0", "-z12",
                "--no-tiny-polygon-reduction", "-r1",
                "--no-feature-limit", "--no-tile-size-limit",
                "--name", f"Wyvern {collection_id.upper()} scene footprints",
                "-L", json.dumps({"file": str(polys), "layer": "footprints"}),
                "-L", json.dumps({"file": str(points), "layer": "centres"}),
            ],
            check=True,
        )


def multihash(path: Path) -> str:
    """file:checksum as a sha2-256 multihash."""
    import hashlib

    return "1220" + hashlib.sha256(path.read_bytes()).hexdigest()


def stamp_file_fields(collection_dir: Path, collection: dict) -> None:
    """Set file:size and file:checksum on each collection asset held locally."""
    for asset in collection.get("assets", {}).values():
        href = asset["href"]
        if "://" in href:
            continue
        path = (collection_dir / href).resolve()
        if path.is_file():
            asset["file:size"] = path.stat().st_size
            asset["file:checksum"] = multihash(path)


BUILT_STATE = ROOT / ".build" / "state.json"


def fingerprint(doc: dict, membership: list) -> str:
    """SHA-256 of an upstream item without its links, plus its Wyvern groupings."""
    import hashlib

    body = {k: v for k, v in doc.items() if k != "links"}
    groups = sorted(f"{g}/{t}" for g, t in membership if g in KEYWORD_GROUPS)
    blob = json.dumps({"item": body, "groups": groups}, sort_keys=True).encode()
    return hashlib.sha256(blob).hexdigest()


def refreshed_digest(collection: dict) -> str:
    """Digest of the parts of collection.json a refresh writes, and the index.

    A restamp with the same snapshot leaves all of them unchanged; a restored
    collection.json, or a build from different upstream content, does not.
    """
    import hashlib

    owned = {
        "updated": collection.get("updated"),
        "extent": collection.get("extent"),
        "summaries": collection.get("summaries"),
        "items": [l for l in collection["links"] if l["rel"] == "item"],
        "index": collection.get("assets", {}).get("items", {}).get("file:checksum"),
    }
    return hashlib.sha256(json.dumps(owned, sort_keys=True).encode()).hexdigest()


def read_built_state() -> dict[str, dict[str, str]]:
    """Item fingerprints of the last build, per collection, for collections
    whose refreshed metadata is still what that build wrote."""
    if not BUILT_STATE.exists():
        return {}
    out = {}
    for cid, entry in json.loads(BUILT_STATE.read_text()).items():
        collection = json.loads((CATALOG / cid / "collection.json").read_text())
        if entry.get("metadata") == refreshed_digest(collection):
            out[cid] = entry["items"]
    return out


def write_built_state(upstream: dict, selected: dict[str, list[str]], refresh: set[str],
                      built: dict[str, dict[str, str]]) -> None:
    """Fingerprints of exactly the upstream items this build wrote.

    tools/sync.py --record takes the state from here, so it can only record
    what the catalog holds, even if upstream changed since the build. A
    collection whose metadata (summaries, extent) was not refreshed keeps
    earlier fingerprints, so an upstream edit there stays pending: those of
    the previous build if its refreshed metadata is still in collection.json
    (a restamp after a refresh) when this build started, else those of the
    last recorded sync.
    """
    recorded_path = ROOT / "state" / "upstream.json"
    recorded = json.loads(recorded_path.read_text()) if recorded_path.exists() else {}
    entries = {}
    for cid, ids in selected.items():
        if cid in refresh:
            items = {i: fingerprint(upstream["items"][i][1], upstream["membership"].get(i, []))
                     for i in ids}
        else:
            earlier = built.get(cid) or recorded.get(cid, {})
            # An earlier fingerprint stands only if it is the item this build
            # read; otherwise the item is pending and the next sync refreshes it.
            items = {}
            for i in ids:
                now = fingerprint(upstream["items"][i][1], upstream["membership"].get(i, []))
                items[i] = now if earlier.get(i) == now else "pending"
        collection = json.loads((CATALOG / cid / "collection.json").read_text())
        entries[cid] = {"metadata": refreshed_digest(collection), "items": items}
    BUILT_STATE.parent.mkdir(exist_ok=True)
    BUILT_STATE.write_text(json.dumps(entries, indent=1, sort_keys=True) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--refresh", nargs="*", metavar="COLLECTION",
        help="follow upstream for these collections (all when none are named)",
    )
    parser.add_argument("--no-data", action="store_true")
    parser.add_argument(
        "--snapshot", metavar="PATH",
        help="read upstream from a crawl saved by tools/sync.py instead of the network",
    )
    parser.add_argument(
        "--allow-removal", action="store_true",
        help="with --refresh: drop listed scenes that upstream no longer serves",
    )
    args = parser.parse_args()

    upstream = wyvern.load_snapshot(args.snapshot) if args.snapshot else wyvern.crawl()
    by_level: dict[str, dict[str, tuple[str, dict]]] = {lvl: {} for lvl in COLLECTIONS.values()}
    for item_id, (url, doc) in upstream["items"].items():
        level = doc["properties"].get("processing:level")
        if level not in by_level:
            sys.exit(f"{item_id}: unexpected processing level {level!r}")
        by_level[level][item_id] = (url, doc)

    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    if args.refresh is None:
        refresh: set[str] = set()
    else:
        refresh = set(args.refresh or COLLECTIONS)
        unknown = refresh - set(COLLECTIONS)
        if unknown:
            sys.exit(f"unknown collection(s): {sorted(unknown)}")

    # The previous build's record, checked against collection.json before
    # this build rewrites it.
    built_before = read_built_state()

    # Phase 1: decide which ids each collection holds, before writing anything.
    collections: dict[str, dict] = {}
    selected: dict[str, list[str]] = {}
    status = 0
    for coll_id, level in COLLECTIONS.items():
        collection = load(CATALOG / coll_id / "collection.json")
        collections[coll_id] = collection
        upstream_ids = sorted(by_level[level])
        listed = listed_ids(collection)
        missing = sorted(set(listed) - set(upstream_ids))
        if missing and not (coll_id in refresh and args.allow_removal):
            # A listed scene that upstream no longer serves is never dropped
            # silently: it may be an outage, not a withdrawal.
            print(f"error  {coll_id}: upstream no longer serves {missing}; "
                  "rerun with --refresh --allow-removal to drop them")
            status = 1
        if coll_id in refresh:
            if not upstream_ids:
                print(f"error  {coll_id}: upstream lists no {level} scenes; refusing to empty it")
                status = 1
            selected[coll_id] = upstream_ids
        else:
            selected[coll_id] = listed
            new = sorted(set(upstream_ids) - set(listed))
            if new:
                print(f"note   {coll_id}: {len(new)} new upstream item(s) left out; "
                      f"run --refresh to add them: {new[:5]}")
    if status:
        return status

    # Captures held at both levels, among the selected ids only, so a related
    # link never points at an item this build does not write.
    scenes: dict[str, dict[str, str]] = {}
    for coll_id, ids in selected.items():
        for item_id in ids:
            scenes.setdefault(scene_key(item_id), {})[coll_id] = item_id

    # Phase 2: write the items, then the collection files.
    for coll_id, level in COLLECTIONS.items():
        collection_dir = CATALOG / coll_id
        collection = collections[coll_id]

        for old in collection_dir.iterdir():
            if old.is_dir() and old.name not in ("styles", "versions") and (old / f"{old.name}.json").exists():
                shutil.rmtree(old)

        items = []
        for item_id in selected[coll_id]:
            url, doc = by_level[level][item_id]
            related = [
                (f"../../{other_coll}/{other_id}/{other_id}.json",
                 f"The same capture at {COLLECTIONS[other_coll]}")
                for other_coll, other_id in scenes[scene_key(item_id)].items()
                if other_coll != coll_id
            ]
            item = wyvern.mirror_item(
                url, doc, coll_id, keywords_for(upstream["membership"].get(item_id, [])), related
            )
            dump(collection_dir / item_id / f"{item_id}.json", item)
            items.append(item)

        if coll_id in refresh:
            others = [link for link in collection["links"] if link["rel"] != "item"]
            collection["links"] = others + [item_link(i) for i in items]
            collection["extent"] = extent(items)
            collection["summaries"] = summaries(items)
            collection["updated"] = now

        # Every collection's index and tiles are rebuilt, because a refresh of
        # one collection can change the related links in the other.
        if args.no_data:
            # The item JSON was just rewritten without the files derived from
            # it. Remove stale ones, so tools/publish.py refuses to publish
            # until a full build makes them again.
            for name in ("items.parquet", "footprints.parquet", "footprints.pmtiles"):
                (collection_dir / name).unlink(missing_ok=True)
        else:
            write_parquet(collection_dir, coll_id, items)
            write_footprints_parquet(collection_dir, items)
            write_pmtiles(collection_dir, coll_id, items)
            stamp_file_fields(collection_dir, collection)
        if coll_id in refresh or not args.no_data:
            dump(collection_dir / "collection.json", collection)
        print(f"ok     {coll_id}: {len(items)} items")
    write_built_state(upstream, selected, refresh, built_before)
    if refresh:
        root_path = CATALOG / "catalog.json"
        root = load(root_path)
        root["updated"] = now
        dump(root_path, root)
    return status


if __name__ == "__main__":
    raise SystemExit(main())

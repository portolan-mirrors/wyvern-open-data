#!/usr/bin/env python3
"""Build the generated part of the catalog from Wyvern's own STAC.

    python3 tools/build.py              # items for the ids collection.json lists
    python3 tools/build.py --refresh    # also take new upstream items, and
                                        # rewrite item links, extent, summaries
                                        # and updated in each collection.json
    python3 tools/build.py --refresh l2a  # the same, for the named collections
    python3 tools/build.py --no-data    # item JSON only (what CI runs)

Writes, under catalog/ and ignored by git:

- ``<collection>/<item id>/<item id>.json``: one mirror item per scene
- ``<collection>/items.parquet``: every item as stac-geoparquet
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
    times = sorted(i["properties"]["datetime"] for i in items)
    return {
        "spatial": {
            "bbox": [[
                min(b[0] for b in boxes),
                min(b[1] for b in boxes),
                max(b[2] for b in boxes),
                max(b[3] for b in boxes),
            ]]
        },
        "temporal": {"interval": [[times[0], times[-1]]]},
    }


def item_link(item: dict) -> dict:
    p = item["properties"]
    return {
        "rel": "item",
        "href": f"./{item['id']}/{item['id']}.json",
        "type": "application/geo+json",
        "title": f"{p['platform']} {p['datetime'][:10]} {p['processing:level']}",
    }


def write_parquet(collection_dir: Path, items: list[dict]) -> None:
    import stac_geoparquet.arrow

    ordered = sorted(items, key=lambda i: (i["properties"]["datetime"], i["id"]))
    reader = stac_geoparquet.arrow.parse_stac_items_to_arrow(ordered)
    stac_geoparquet.arrow.to_parquet(reader.read_all(), collection_dir / "items.parquet")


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


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--refresh", nargs="*", metavar="COLLECTION",
        help="follow upstream for these collections (all when none are named)",
    )
    parser.add_argument("--no-data", action="store_true")
    args = parser.parse_args()

    upstream = wyvern.crawl()
    by_level: dict[str, dict[str, tuple[str, dict]]] = {lvl: {} for lvl in COLLECTIONS.values()}
    for item_id, (url, doc) in upstream["items"].items():
        level = doc["properties"].get("processing:level")
        if level not in by_level:
            sys.exit(f"{item_id}: unexpected processing level {level!r}")
        by_level[level][item_id] = (url, doc)

    # Scenes held at both levels, keyed by the id without the level suffix.
    scenes: dict[str, dict[str, str]] = {}
    for coll_id, level in COLLECTIONS.items():
        for item_id in by_level[level]:
            scenes.setdefault(scene_key(item_id), {})[coll_id] = item_id

    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    if args.refresh is None:
        refresh: set[str] = set()
    else:
        refresh = set(args.refresh or COLLECTIONS)
        unknown = refresh - set(COLLECTIONS)
        if unknown:
            sys.exit(f"unknown collection(s): {sorted(unknown)}")
    status = 0
    for coll_id, level in COLLECTIONS.items():
        collection_dir = CATALOG / coll_id
        collection_path = collection_dir / "collection.json"
        collection = load(collection_path)
        upstream_ids = sorted(by_level[level])
        if coll_id in refresh:
            ids = upstream_ids
        else:
            ids = listed_ids(collection)
            missing = sorted(set(ids) - set(upstream_ids))
            if missing:
                print(f"error  {coll_id}: upstream no longer serves {missing}")
                status = 1
                continue
            new = sorted(set(upstream_ids) - set(ids))
            if new:
                print(f"note   {coll_id}: {len(new)} new upstream item(s) left out; "
                      f"run --refresh to add them: {new[:5]}")

        for old in collection_dir.iterdir():
            if old.is_dir() and old.name not in ("styles",) and (old / f"{old.name}.json").exists():
                shutil.rmtree(old)

        items = []
        for item_id in ids:
            url, doc = by_level[level][item_id]
            related = []
            for other_coll, other_id in scenes[scene_key(item_id)].items():
                if other_coll != coll_id:
                    related.append((
                        f"../../{other_coll}/{other_id}/{other_id}.json",
                        f"The same capture at {COLLECTIONS[other_coll]}",
                    ))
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

        # A named refresh rebuilds the data files of those collections only.
        if not args.no_data and (not args.refresh or coll_id in refresh):
            write_parquet(collection_dir, items)
            write_pmtiles(collection_dir, coll_id, items)
            stamp_file_fields(collection_dir, collection)
        if coll_id in refresh or (not args.no_data and not args.refresh):
            dump(collection_path, collection)
        print(f"ok     {coll_id}: {len(items)} items")
    if refresh:
        root_path = CATALOG / "catalog.json"
        root = load(root_path)
        root["updated"] = now
        dump(root_path, root)
    return status


if __name__ == "__main__":
    raise SystemExit(main())

"""Read Wyvern's Open Data Program STAC and turn its items into mirror items.

Pure functions plus one crawler. ``tools/build.py`` drives them.

The upstream catalog at https://wyvern-odp.com/catalog.json files every item
several times: once under ``year/<yyyy>/`` (L2A) or ``l1b/`` (L1B), and again
under each ``application/<name>/`` and ``product-type/<name>/`` collection it
belongs to. The copies are identical apart from their links. This module reads
each item once, from its year or ``l1b`` collection, and reads the other
collections only for their item lists, which become ``keywords``.
"""
from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

UPSTREAM_ROOT = "https://wyvern-odp.com/catalog.json"
USER_AGENT = "portolan-mirror-build"

LICENSE_PDF = (
    "https://cdn.prod.website-files.com/69403d531a97ab3d1e6f464a/"
    "6995d427fbcb9c2b24ebb23c_Wyvern%20EULA%20Public%20Release%20License.pdf"
)
LICENSE_TITLE = "Wyvern EULA Public Release License (grants CC BY 4.0)"

HOST = {
    "name": "Portolan Mirrors",
    "roles": ["host"],
    "url": "https://github.com/portolan-mirrors/wyvern-open-data",
    "email": "nissim@radiant.earth",
}

# Upstream asset key -> mirror asset key. Upstream keys are display titles with
# spaces. The mirror uses short keys and keeps the upstream title.
ASSET_KEYS = {
    "Cloud optimized GeoTiff": "data",
    "Overview image": "overview",
    "Thumbnail image": "thumbnail",
    "Data Mask": "data-mask",
    "Pixel Quality Mask": "pixel-quality-mask",
}
# The delivery ZIP becomes an item link, not an asset. It is not cloud-native,
# and upstream gives no size or checksum for it.
ARCHIVE_KEY = "zip_file"
# The upstream "stac_metadata" asset is a copy of the item JSON itself. The
# mirror item links it as rel=canonical instead.
DROPPED_ASSETS = {"stac_metadata"}

EXTENSIONS = [
    "https://stac-extensions.github.io/processing/v1.2.0/schema.json",
    "https://stac-extensions.github.io/classification/v2.0.0/schema.json",
    "https://stac-extensions.github.io/sat/v1.0.0/schema.json",
    "https://stac-extensions.github.io/view/v1.0.0/schema.json",
    "https://stac-extensions.github.io/projection/v2.0.0/schema.json",
    "https://stac-extensions.github.io/eo/v2.0.0/schema.json",
    "https://stac-extensions.github.io/raster/v2.0.0/schema.json",
    "https://stac-extensions.github.io/file/v2.1.0/schema.json",
]

# eo:bands and raster:bands keys (STAC 1.0) -> keys of one STAC 1.1 band.
EO_BAND_KEYS = {
    "name": "name",
    "description": "description",
    "common_name": "eo:common_name",
    "center_wavelength": "eo:center_wavelength",
    "full_width_half_max": "eo:full_width_half_max",
    "solar_illumination": "eo:solar_illumination",
}
RASTER_BAND_KEYS = {
    "nodata": "nodata",
    "data_type": "data_type",
    "unit": "unit",
    "sampling": "raster:sampling",
    "scale": "raster:scale",
    "offset": "raster:offset",
    "classification:classes": "classification:classes",
}


def get_json(url: str) -> dict:
    """GET one JSON document. Retry on 429 and transient errors."""
    for attempt in range(6):
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return json.load(response)
        except urllib.error.HTTPError as exc:
            if exc.code == 429:
                time.sleep(int(exc.headers.get("Retry-After") or 60))
                continue
            if exc.code < 500 or attempt == 5:
                raise
        except urllib.error.URLError:
            if attempt == 5:
                raise
        time.sleep(2 ** attempt)
    raise RuntimeError(f"gave up on {url}")


def child_hrefs(doc: dict, base: str, rel: str) -> list[str]:
    return [
        urllib.parse.urljoin(base, link["href"])
        for link in doc.get("links", [])
        if link.get("rel") == rel
    ]


def item_id_from_href(href: str) -> str:
    """Upstream item hrefs end in <id>/<id>.json."""
    return href.rstrip("/").rsplit("/", 1)[-1].removesuffix(".json")


def crawl(workers: int = 4) -> dict:
    """Read the upstream tree.

    Returns {"root": doc, "collections": {url: doc}, "items": {id: (url, doc)},
    "membership": {id: [(group, collection title), ...]}}. Items are read only
    from the year collections and l1b.
    """
    root = get_json(UPSTREAM_ROOT)
    collections: dict[str, dict] = {}
    frontier = child_hrefs(root, UPSTREAM_ROOT, "child")
    while frontier:
        with ThreadPoolExecutor(workers) as pool:
            docs = list(pool.map(get_json, frontier))
        nxt = []
        for url, doc in zip(frontier, docs):
            if doc.get("type") == "Collection":
                collections[url] = doc
            else:
                nxt.extend(child_hrefs(doc, url, "child"))
        frontier = nxt

    membership: dict[str, list[tuple[str, str]]] = {}
    item_urls: dict[str, str] = {}
    for url, doc in collections.items():
        group = urllib.parse.urlparse(url).path.strip("/").split("/")[0]
        for href in child_hrefs(doc, url, "item"):
            item_id = item_id_from_href(href)
            membership.setdefault(item_id, []).append((group, doc.get("title") or doc["id"]))
            if group in ("year", "l1b"):
                item_urls[item_id] = href

    urls = sorted(item_urls.values())
    with ThreadPoolExecutor(workers) as pool:
        docs = list(pool.map(get_json, urls))
    items = {}
    for url, doc in zip(urls, docs):
        if doc["id"] != item_id_from_href(url):
            raise ValueError(f"{url} holds item {doc['id']}")
        items[doc["id"]] = (url, doc)
    return {
        "root": root,
        "collections": collections,
        "items": items,
        "membership": membership,
    }


def save_snapshot(upstream: dict, path) -> None:
    """Write one crawl to disk, so every later step reads the same upstream."""
    import pathlib

    body = {
        "root": upstream["root"],
        "collections": upstream["collections"],
        "items": {k: list(v) for k, v in upstream["items"].items()},
        "membership": {k: [list(m) for m in v] for k, v in upstream["membership"].items()},
    }
    pathlib.Path(path).write_text(json.dumps(body))


def load_snapshot(path) -> dict:
    import pathlib

    body = json.loads(pathlib.Path(path).read_text())
    return {
        "root": body["root"],
        "collections": body["collections"],
        "items": {k: tuple(v) for k, v in body["items"].items()},
        "membership": {k: [tuple(m) for m in v] for k, v in body["membership"].items()},
    }


def class_title(name: str) -> str:
    """'no-pixel-quality-condition' -> 'No pixel quality condition'."""
    return name.replace("-", " ").replace("_", " ").capitalize()


def band_free(text: str, band_name: str) -> str:
    """Drop the band name from a class description, so every band of a mask
    carries the same class list (and item_assets can declare it once)."""
    return re.sub(rf"\s+in {re.escape(band_name)}$", " in this band", text)


def mirror_classes(classes: list[dict], band_name: str) -> list[dict]:
    out = []
    for entry in classes:
        entry = dict(entry)
        entry.setdefault("title", class_title(entry["name"]))
        if entry.get("description"):
            entry["description"] = band_free(entry["description"], band_name)
        out.append(entry)
    return out


def merge_bands(asset: dict) -> list[dict]:
    """Zip eo:bands and raster:bands into STAC 1.1 bands."""
    eo = asset.get("eo:bands") or []
    raster = asset.get("raster:bands") or []
    if eo and raster and len(eo) != len(raster):
        raise ValueError(f"{asset['href']}: {len(eo)} eo:bands, {len(raster)} raster:bands")
    bands = []
    for index in range(max(len(eo), len(raster))):
        band: dict = {}
        for src, dst in EO_BAND_KEYS.items():
            if index < len(eo) and eo[index].get(src) not in (None, ""):
                band[dst] = eo[index][src]
        for src, dst in RASTER_BAND_KEYS.items():
            if index < len(raster) and raster[index].get(src) not in (None, ""):
                band[dst] = raster[index][src]
        if "classification:classes" in band:
            base_name = band.get("name", "").removesuffix(" Pixel Quality Mask")
            band["classification:classes"] = mirror_classes(band["classification:classes"], base_name)
        bands.append(band)
    return bands


def as_list(value) -> list[str]:
    """Upstream writes some roles as a bare string."""
    if isinstance(value, str):
        return [value]
    return list(value or [])


def mirror_asset(key: str, asset: dict, level: str) -> dict:
    out = {"href": asset["href"], "type": asset["type"]}
    for field in ("title", "description"):
        if asset.get(field):
            out[field] = asset[field]
    out["roles"] = as_list(asset.get("roles"))
    bands = merge_bands(asset)
    if bands:
        out["bands"] = bands
    for field in ("file:checksum", "file:size"):
        if field in asset:
            out[field] = asset[field]
    if key == "data":
        out["title"] = (
            "Surface reflectance COG (L2A)" if level == "L2A"
            else "Top-of-atmosphere radiance COG (L1B)"
        )
    return out


def mirror_item(
    upstream_url: str,
    doc: dict,
    collection_id: str,
    keywords: list[str],
    related: list[tuple[str, str]],
) -> dict:
    """Return the mirror item for one upstream item.

    ``related`` lists (href, title) pairs of the same scene at another
    processing level, relative to the item's own directory.
    """
    props = dict(doc["properties"])
    level = props.get("processing:level")
    props["license"] = "CC-BY-4.0"
    if "proj:epsg" in props:
        epsg = props.pop("proj:epsg")
        props["proj:code"] = f"EPSG:{epsg}"
    producers = [p for p in props.get("providers", []) if "host" not in p.get("roles", [])]
    props["providers"] = producers + [HOST]
    if keywords:
        props["keywords"] = keywords

    assets = {}
    for upstream_key, asset in doc["assets"].items():
        if upstream_key in DROPPED_ASSETS or upstream_key == ARCHIVE_KEY:
            continue
        key = ASSET_KEYS.get(upstream_key)
        if key is None:
            raise ValueError(f"{doc['id']}: unmapped asset key {upstream_key!r}")
        assets[key] = mirror_asset(key, asset, level)

    links = [
        {"rel": "root", "href": "../../catalog.json", "type": "application/json"},
        {"rel": "parent", "href": "../collection.json", "type": "application/json"},
        {"rel": "collection", "href": "../collection.json", "type": "application/json"},
        {
            "rel": "license",
            "href": LICENSE_PDF,
            "type": "application/pdf",
            "title": LICENSE_TITLE,
        },
        {
            "rel": "canonical",
            "href": upstream_url,
            "type": "application/geo+json",
            "title": "This item in Wyvern's own STAC catalog",
        },
    ]
    archive = doc["assets"].get(ARCHIVE_KEY)
    if archive:
        links.append({
            "rel": "alternate",
            "href": archive["href"],
            "type": "application/zip",
            "title": "Delivery ZIP from Wyvern: this scene's COG and every sidecar file",
        })
    for href, title in related:
        links.append({"rel": "related", "href": href, "type": "application/geo+json", "title": title})

    return {
        "type": "Feature",
        "stac_version": "1.1.0",
        "stac_extensions": EXTENSIONS,
        "id": doc["id"],
        "geometry": doc["geometry"],
        "bbox": doc["bbox"],
        "properties": props,
        "links": links,
        "assets": assets,
        "collection": collection_id,
    }

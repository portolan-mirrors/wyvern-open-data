#!/usr/bin/env python3
"""Generate every README.md under catalog/ from the STAC and the item JSON.

    python3 tools/build_docs.py

Run it after tools/build.py. Counts, tables, extents and sizes come from the
generated items, so the READMEs agree with the metadata. Do not edit a README
by hand: change the prose here, or the STAC it reads, and rerun. AGENTS.md
files are hand-written and are not touched.

Sources for the prose, all read on 2026-12-24:

- Program post: https://www.wyvern.space/blog/wyvern-launches-open-data-program-to-provide-unrestricted-hyperspectral-data-access
- Licence PDF: the Wyvern EULA Public Release License, linked from every item
- Processing levels: https://guide.wyvern.space/data-product-guide/technical-specifications/processing-levels/
- Product specifications: https://guide.wyvern.space/data-product-guide/technical-specifications/product-specifications
- Spectral bands: https://guide.wyvern.space/data-product-guide/technical-specifications/spectral-bands
- Masks: https://guide.wyvern.space/data-product-guide/file-formats/usable-data-mask
  and https://guide.wyvern.space/data-product-guide/file-formats/pixel-quality-mask
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "catalog"
PUBLIC = "https://data.source.coop/portolan-mirrors/wyvern-open-data"
HUMAN = "https://source.coop/portolan-mirrors/wyvern-open-data"
REPO = "https://github.com/portolan-mirrors/wyvern-open-data"
BROWSER_BASE = "https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/wyvern-open-data"
UPSTREAM_YEAR = "https://wyvern-odp.com/year/"

POST = "https://www.wyvern.space/blog/wyvern-launches-open-data-program-to-provide-unrestricted-hyperspectral-data-access"
GUIDE = "https://guide.wyvern.space/data-product-guide/technical-specifications"
LEVELS = f"{GUIDE}/processing-levels/"
SPECS = f"{GUIDE}/product-specifications"
BANDS = f"{GUIDE}/spectral-bands"
MASKS = "https://guide.wyvern.space/data-product-guide/file-formats"
LICENSE_PDF = (
    "https://cdn.prod.website-files.com/69403d531a97ab3d1e6f464a/"
    "6995d427fbcb9c2b24ebb23c_Wyvern%20EULA%20Public%20Release%20License.pdf"
)

LICENSE_SECTION = f"""## License

CC BY 4.0 ([`CC-BY-4.0`](https://creativecommons.org/licenses/by/4.0/)).
Wyvern's [program post]({POST}) puts the data "under the flexible public
release creative commons license (CC BY 4.0)". Each upstream item links the
[Wyvern EULA Public Release License]({LICENSE_PDF}), which says:

> Wyvern grants to Customer or End Customer the Licensed Material under the
> terms and conditions of the Creative Commons Attribution 4.0 International
> (CC BY 4.0) license.

The same PDF asks for this notice on or next to the imagery and anything
derived from it: "© [YEAR] Wyvern Incorporated. All Rights Reserved." The
Wyvern name and logo stay Wyvern trademarks.

Wyvern's own STAC items set `license` to `proprietary` while their collections
say `CC-BY-4.0`. This mirror sets `CC-BY-4.0` on every item, from the grant
above, and keeps the link to the PDF.
"""


def load(path: Path) -> dict:
    return json.loads(path.read_text())


def items_of(collection_dir: Path) -> list[dict]:
    collection = load(collection_dir / "collection.json")
    return [
        load(collection_dir / link["href"])
        for link in collection["links"]
        if link["rel"] == "item"
    ]


def size(n: int) -> str:
    return f"{n / 1e9:,.1f} GB" if n >= 1e9 else f"{n / 1e6:,.1f} MB"


def table(header: list[str], rows: list[list]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)


def scenes_table(items: list[dict]) -> str:
    platforms = sorted({i["properties"]["platform"] for i in items})
    years = sorted({i["properties"]["datetime"][:4] for i in items})
    count = Counter((i["properties"]["datetime"][:4], i["properties"]["platform"]) for i in items)
    rows = [
        [y] + [count[(y, p)] or "" for p in platforms] + [sum(count[(y, p)] for p in platforms)]
        for y in years
    ]
    rows.append(["**All**"] + [sum(count[(y, p)] for y in years) for p in platforms] + [len(items)])
    return table(["Year"] + platforms + ["Scenes"], rows)


def band_table(items: list[dict]) -> str:
    sets: dict[str, list[dict]] = {}
    for item in items:
        sets.setdefault(item["properties"]["platform"], item["assets"]["data"]["bands"])
    platforms = sorted(sets)
    depth = max(len(b) for b in sets.values())
    rows = []
    for index in range(depth):
        row = [index + 1]
        for platform in platforms:
            bands = sets[platform]
            if index < len(bands):
                b = bands[index]
                row.append(f"{b['eo:center_wavelength'] * 1000:.0f} ({b['eo:full_width_half_max'] * 1000:.1f})")
            else:
                row.append("")
        rows.append(row)
    return table(["Band"] + platforms, rows)


def size_rows(items: list[dict]) -> list[list]:
    totals: Counter = Counter()
    for item in items:
        for key, asset in item["assets"].items():
            totals[key] += asset.get("file:size", 0)
    return [[f"`{k}`", size(v)] for k, v in sorted(totals.items(), key=lambda kv: -kv[1])] + [
        ["**All declared**", size(sum(totals.values()))]
    ]


def keyword_rows(items: list[dict]) -> list[list]:
    count = Counter(k for i in items for k in i["properties"].get("keywords", []))
    return [[k, n] for k, n in sorted(count.items(), key=lambda kv: (-kv[1], kv[0]))]


LEVEL_TEXT = {
    "l2a": f"""Level-2A is surface reflectance. Wyvern's [processing levels guide]({LEVELS})
says L2A products "have undergone atmospheric correction and reprojection to a
projected map coordinate system". The correction uses "the 6S radiative transfer
model and VIIRS provided atmospheric data", and falls back to "forecasted
atmospheric parameters" when VIIRS data is missing. Pixels are UTM / WGS84 at
5 m. Values are `uint16` reflectance scaled by 0.0001 (the `raster:scale` of
each band), with 65535 as nodata.""",
    "l1b": f"""Level-1B is top-of-atmosphere radiance. Wyvern's [processing levels guide]({LEVELS})
says L1B products "have been geometrically corrected to a map-projected north-up
Geographic WGS84 (EPSG:4326)" and are "radiometrically corrected to
top-of-atmosphere radiance". Values are `float32` radiance in
W⋅sr⁻¹⋅m⁻²⋅µm⁻¹ with no scale factor, and the pixel size is the angular
equivalent of 5 m at the scene centre. No atmospheric correction is applied:
use [l2a](../l2a/README.md) for surface reflectance.""",
}


QUICKSTART_MORE = {
    "l2a": "[AGENTS.md](./AGENTS.md) has more recipes: band selection by"
           " wavelength, application keywords, a point search, and reading one"
           " band window of reflectance from a COG with rasterio.",
    "l1b": "[AGENTS.md](./AGENTS.md) has more recipes: scenes by satellite and"
           " band count, and the join to the L2A item of the same capture.",
}


def browser(rel: str) -> str:
    """The data browser page of a published JSON file, by its path under PUBLIC."""
    return f"{BROWSER_BASE}/{rel}"


def nav_line(rel: str) -> str:
    return (f"**[Open in data browser]({browser(rel)}) · [Source repository]({REPO})"
            f" · [Report a problem]({REPO}/issues) · [Hosting repository]({HUMAN})**")


def set_links(doc: dict, generated: list[dict], owned: set[str]) -> None:
    """Replace the links this script owns, keep every other link in place."""
    keep = [l for l in doc["links"] if l["rel"] not in owned
            and not (l["rel"] == "alternate" and l.get("type") == "text/html"
                     and l["href"].startswith(BROWSER_BASE))
            and not (l["rel"] == "via" and l["href"].startswith(UPSTREAM_YEAR))]
    items = [l for l in keep if l["rel"] == "item"]
    other = [l for l in keep if l["rel"] != "item"]
    doc["links"] = other + generated + items


def navigation(rel: str, title: str) -> list[dict]:
    return [
        {"rel": "alternate", "href": browser(rel), "type": "text/html",
         "title": f"{title} in the Portolan data browser"},
        {"rel": "vcs", "href": REPO, "type": "text/html",
         "title": "Source repository of this catalog"},
        {"rel": "issues", "href": f"{REPO}/issues", "type": "text/html",
         "title": "Report a problem with this catalog"},
        {"rel": "about", "href": HUMAN, "type": "text/html",
         "title": "The mirror's page on Source Cooperative"},
    ]


def write_links() -> None:
    """Navigation links on every catalog and collection, and l2a's upstream links."""
    root_path = CATALOG / "catalog.json"
    root = load(root_path)
    set_links(root, navigation("catalog.json", "This catalog"), {"vcs", "issues", "about"})
    dump(root_path, root)
    for cid in ("l2a", "l1b"):
        path = CATALOG / cid / "collection.json"
        collection = load(path)
        generated = navigation(f"{cid}/collection.json", "This collection")
        if cid == "l2a":
            # Wyvern has no single L2A collection: it files the scenes in one
            # collection per year, under its year catalog.
            years = sorted({
                link["href"].rsplit("/", 2)[0] + "/collection.json"
                for item in items_of(CATALOG / cid) for link in item["links"]
                if link["rel"] == "canonical"
            })
            generated += [{"rel": "canonical", "href": f"{UPSTREAM_YEAR}catalog.json",
                           "type": "application/json",
                           "title": "Wyvern's year catalog, which files these scenes in one collection per year"}]
            generated += [{"rel": "via", "href": url, "type": "application/json",
                           "title": f"Wyvern's {url.rsplit('/', 2)[1]} collection"} for url in years]
            owned = {"vcs", "issues", "about", "canonical"}
        else:
            owned = {"vcs", "issues", "about"}
        set_links(collection, generated, owned)
        dump(path, collection)


def dump(path: Path, doc: dict) -> None:
    path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n")


LEVEL_LIMITS = {
    "l2a": [
        "- Not orthorectified. Wyvern's [processing levels guide]({levels}) says L2A"
        " has \"the same geometric accuracy as Level-1B\"; see the catalog-wide"
        " geolocation figure below.",
        "- Where VIIRS atmospheric data is missing, the correction uses"
        " \"forecasted atmospheric parameters\" (same guide). The items do not say"
        " which scenes used the fallback.",
    ],
    "l1b": [
        "- Not atmospherically corrected: radiance includes the atmosphere's"
        " contribution, so values from scenes under different skies are not"
        " comparable as surface signal. Use [l2a](../l2a/README.md) for that.",
        "- Geographic coordinates: each scene's pixel size in degrees is chosen"
        " to be about 5 m by 5 m on the ground at the scene centre, so the two"
        " angular sizes differ away from the equator and the ground size drifts"
        " across a scene. Measure distances in metres after reprojecting.",
        "- {related} of {count} scenes have an L2A twin; the others exist only as"
        " radiance.",
    ],
}


def collection_readme(cid: str) -> str:
    collection_dir = CATALOG / cid
    collection = load(collection_dir / "collection.json")
    items = items_of(collection_dir)
    times = sorted(i["properties"]["datetime"] for i in items)
    styles = [a for a in collection["assets"].values() if "style" in a.get("roles", [])]
    related = sum(1 for i in items for link in i["links"] if link["rel"] == "related")
    sources = [l for l in collection["links"] if l["rel"] in ("canonical", "via")
               and "wyvern-odp.com" in l["href"]]

    parts = [
        f"# {collection['title']}",
        "",
        nav_line(f"{cid}/collection.json"),
        "",
        collection["description"],
        "",
        "Read [AGENTS.md](./AGENTS.md) for recipes, join keys and quirks, and the"
        " [catalog README](../README.md) for what the program is, the files of each"
        " scene, the license and the limitations every collection shares.",
        "",
        LEVEL_TEXT[cid],
        "",
        f"This collection holds **{len(items)} scenes** captured between"
        f" {times[0][:10]} and {times[-1][:10]}:",
        "",
        scenes_table(items),
        "",
    ]
    if cid == "l1b":
        parts += [
            f"{related} of these scenes also appear in [l2a](../l2a/README.md);"
            " each such item has a `related` link to the L2A item of the same capture.",
            "",
        ]
    keywords = keyword_rows(items)
    if keywords:
        ranges = {"Standard VNIR", "Extended VNIR"}
        no_app = sum(1 for i in items if not set(i["properties"].get("keywords", [])) - ranges)
        parts += [
            "Wyvern files each scene under one spectral range and most under one or"
            f" more applications; {no_app} {'scene has' if no_app == 1 else 'scenes have'} no application label. The mirror"
            " keeps those labels in each item's `keywords`:",
            "",
            table(["Keyword (Wyvern's label)", "Scenes"], keywords),
            "",
            "A scene can carry several application labels, so the counts add up to"
            " more than the scene total. Wyvern does not define the labels beyond"
            " their names.",
            "",
        ]
    parts += [
        "## Bands",
        "",
        "Centre wavelength and, in brackets, full width at half maximum, in nm,"
        " for each satellite in this collection, as its item JSON states them:",
        "",
        band_table(items),
        "",
        "## Size",
        "",
        "Bytes declared in the items' `file:size` (the ZIPs declare none):",
        "",
        table(["Asset", "Total"], size_rows(items)),
        "",
        "## Quickstart",
        "",
        "Count scenes by year from the item index with DuckDB:",
        "",
        "```sql",
        "SELECT year(datetime AT TIME ZONE 'UTC') AS year, count(*) AS scenes",
        f"FROM read_parquet('{PUBLIC}/{cid}/items.parquet')",
        "GROUP BY year",
        "ORDER BY year;",
        "```",
        "",
        "It returns (generated from the same items at the last sync; years are UTC):",
        "",
        table(["year", "scenes"], sorted(Counter(int(t[:4]) for t in times).items())),
        "",
        "Every item's `license` is `CC-BY-4.0`; this returns 0:",
        "",
        "```sql",
        "SELECT count(*) AS not_cc_by",
        f"FROM read_parquet('{PUBLIC}/{cid}/items.parquet')",
        "WHERE license <> 'CC-BY-4.0';",
        "```",
        "",
        QUICKSTART_MORE[cid],
        "",
        "## Maps",
        "",
        "[footprints.pmtiles](./footprints.pmtiles) holds each scene's footprint"
        " (layer `footprints`) and a centre point (layer `centres`) with the"
        " properties `id`, `datetime`, `year`, `platform`, `band_count`,"
        " `spectral_range`, `eo:cloud_cover`, `view:off_nadir` and `keywords`."
        " [footprints.parquet](./footprints.parquet) holds the same footprints and"
        " properties as GeoParquet, one row per scene."
        " The styles draw the centres below zoom 7 and the footprints from zoom 5:",
        "",
    ]
    parts += [f"- **{s['title']}**: {s['description']}" for s in styles]
    parts += [
        "",
        "The thumbnail shows the default style over the whole collection.",
        "",
        "## Known limitations",
        "",
    ]
    parts += [line.format(levels=LEVELS, related=related, count=len(items))
              for line in LEVEL_LIMITS[cid]]
    parts += [
        "",
        "The [catalog README](../README.md#known-limitations) lists the limitations"
        " both collections share: geolocation accuracy, signal to noise, Wyvern's"
        " choice of scenes, clouds, and the rate limit.",
        "",
        "## Provenance",
        "",
        "Built by [tools/build.py]({repo}/blob/main/tools/build.py) from".format(repo=REPO)
        + " " + ", ".join(f"[{l['title']}]({l['href']})" for l in sources) + "."
        " The catalog README lists what the mirror changes in Wyvern's metadata.",
        "",
        f"`updated` on this collection is the last sync, {collection.get('updated', 'not yet set')}.",
        "",
    ]
    return "\n".join(parts)


FILES_TABLE = table(
    ["Asset or link", "What it is", "Host"],
    [
        ["`data`", "The image: one Cloud Optimized GeoTIFF, one band per wavelength", "wyvern-data.com"],
        ["`data-mask`", f"[Usable data mask]({MASKS}/usable-data-mask): clear, cloud, haze, cloud shadow (1 = present, 0 = not, 255 = nodata)", "wyvern-data.com"],
        ["`pixel-quality-mask`", f"[Pixel quality mask]({MASKS}/pixel-quality-mask): one band per image band, 0 = no documented condition, 1 = interpolated, 255 = nodata", "wyvern-data.com"],
        ["`overview`", "Full-resolution approximate true-colour PNG (not georeferenced)", "wyvern-odp.com"],
        ["`thumbnail`", "Low-resolution approximate true-colour PNG", "wyvern-odp.com"],
        ["`alternate` link", "Wyvern's delivery ZIP: the COG and every sidecar file", "wyvern-data.com"],
        ["`canonical` link", "The same item in Wyvern's own STAC catalog", "wyvern-odp.com"],
    ],
)


def root_readme() -> str:
    root = load(CATALOG / "catalog.json")
    rows = []
    total = 0
    for link in root["links"]:
        if link["rel"] != "child":
            continue
        cdir = (CATALOG / link["href"]).parent
        c = load(cdir / "collection.json")
        items = items_of(cdir)
        total += len(items)
        t = c["extent"]["temporal"]["interval"][0]
        rows.append([
            f"[{c['id']}]({browser(f'{cdir.name}/collection.json')})", c["title"], len(items),
            f"{t[0][:10]} to {t[1][:10]}", f"[README](./{cdir.name}/README.md)",
        ])
    return "\n".join([
        f"# {root['title']}",
        "",
        nav_line("catalog.json"),
        "",
        root["description"],
        "",
        f"The public root is `{PUBLIC}/catalog.json`. Read [AGENTS.md](./AGENTS.md)"
        " before you query.",
        "",
        "## Collections",
        "",
        table(["Collection", "Title", "Scenes", "Captured", "Docs"], rows),
        "",
        f"{total} items in all.",
        "",
        "## What the data shows",
        "",
        f"Wyvern builds and flies the Dragonette hyperspectral satellites. Its"
        f" [Open Data Program]({POST}) gives away a selection of their scenes; the"
        f" launch post lists \"forests, wildfire events, pivot and row crop fields,"
        f" coastal bathymetry, open pit mines, solar farms and well sites\" among"
        f" them. Each scene is a strip about 20 km wide (\"Image Scene Swath Width"
        f" At Nadir | 20 km (Fixed)\", [product specifications]({SPECS})) at a"
        f" ground sample distance of 5.2 to 5.3 m (`gsd`), with 23 or 31 narrow"
        f" bands across the visible and near infrared. Each capture is offered as"
        f" top-of-atmosphere radiance (L1B), surface reflectance (L2A), or both.",
        "",
        f"Dragonette-001 records 23 bands from 503 nm to 799 nm (\"standard VNIR\")."
        f" Dragonette-002, -003 and -004 record 31 bands from 445 nm to 870 nm"
        f" (\"extended VNIR\"). Wyvern's [spectral bands page]({BANDS}) says extended"
        f" VNIR centres \"are within +/- 1 nm from these values\" and that"
        f" \"Individual satellites have consistent band centre wavelengths\". In the"
        f" item JSON they are `bands[].eo:center_wavelength` and"
        f" `bands[].eo:full_width_half_max` on the `data` asset, in micrometres."
        f" Band names such as `Band_503nm` encode the centre wavelength, rounded to"
        f" the nanometre. Each collection README tables the bands of its satellites.",
        "",
        "Every scene has these files:",
        "",
        FILES_TABLE,
        "",
        "## Who should use it",
        "",
        "Researchers, students and analysts who want to try spaceborne"
        " hyperspectral imagery without a purchase or a sign-up. Wyvern's"
        f" [program post]({POST}) says the program aims \"to help accelerate"
        " testing and adoption of data for transformative applications across"
        " industry, government, and academia\". The scenes suit method"
        " development: spectral indices, unmixing, classification of crops,"
        " minerals or water, and comparison with multispectral sensors. Wyvern"
        " labels most L2A scenes with the applications they suit (Agriculture,"
        " Coastal, Mining, Forestry, Disaster and others; see the l2a README).",
        "",
        f"They do not suit monitoring a place over time or mapping a region"
        f" wall to wall: the archive is {total} scenes chosen by Wyvern,"
        " not a systematic acquisition. The imagery is not orthorectified, so it"
        " is not fit for survey-grade positioning.",
        "",
        "## Known limitations",
        "",
        f"- Not orthorectified. The [product specifications]({SPECS}) give a"
        f" geolocation accuracy over land of \"25 m to 100 m (Dependent Upon"
        f" Location)\" (CE90), so expect offsets of several pixels against other"
        f" imagery.",
        "- Signal to noise differs by satellite. The same page lists mean SNR"
        " over all bands of 91:1 (Dragonette-1), 97:1 (-2), 109:1 (-3) and 165:1"
        " (-4) as \"typical values, not guaranteed minimums\". The items carry no"
        " per-scene uncertainty.",
        "- The scenes are a selection, not a survey: Wyvern chose them. Do not read"
        " coverage, frequency or absence of scenes as a property of the places.",
        "- Clouds are in the data. Use `eo:cloud_cover` to filter and the"
        " `data-mask` to drop cloudy pixels.",
        "- The `overview` and `thumbnail` PNGs carry no georeferencing, and no"
        " collection has an overview mosaic: the scenes are 20 km strips scattered"
        " over the world.",
        "- The two band sets differ, so a 23-band and a 31-band scene cannot be"
        " stacked band for band. Match on wavelength, not band index.",
        "- wyvern-data.com rate-limits bursts with HTTP 429. See AGENTS.md.",
        "",
        LICENSE_SECTION,
        "## Provenance and maintenance",
        "",
        f"The producer is [Wyvern Inc.](https://www.wyvern.space/). This is a"
        f" mirror of Wyvern's STAC catalog at <https://wyvern-odp.com/catalog.json>,"
        f" which files the L2A scenes by year and the L1B scenes in one collection,"
        f" and lists each L2A scene again by spectral range and most by application. It is"
        f" maintained in git at <{REPO}>, whose README says how to rebuild and"
        f" publish it and how a daily job follows new scenes. The imagery stays on"
        f" Wyvern's servers. This catalog publishes the STAC, an item index per"
        f" collection, the scene footprints as GeoParquet and as vector tiles,"
        f" styles and thumbnails, and changes"
        f" Wyvern's metadata only like this:",
        "",
        "- `license` is `CC-BY-4.0`, not `proprietary` (see License).",
        "- STAC 1.1: `eo:bands` and `raster:bands` merge into `bands`, and"
        " `proj:epsg` becomes `proj:code`.",
        "- Asset keys are short (`data`, `data-mask`, ...). The upstream titles"
        " stay, except that the `data` asset is titled by level (\"Surface"
        " reflectance COG (L2A)\", \"Top-of-atmosphere radiance COG (L1B)\")."
        " The upstream `stac_metadata` asset becomes a `canonical` link and the"
        " ZIP an `alternate` link.",
        "- Classification classes get a `title`, and their descriptions name"
        " \"this band\" rather than the band, so one class list covers every band.",
        "- Wyvern's application and spectral-range groupings become `keywords`.",
        "- L1B and L2A items of the same capture link each other with `related`.",
        "- Wyvern stays the licensor, producer and processor. Each item and"
        " collection adds Portolan Mirrors as the `host` provider (contact"
        " nissim@radiant.earth), replacing any host entry upstream.",
        "",
        f"Contact: nissim@radiant.earth, or open an issue at <{REPO}/issues>.",
        f"Last sync: {root.get('updated', 'not yet set')}.",
        "",
    ])


def main() -> None:
    write_links()
    (CATALOG / "README.md").write_text(root_readme())
    for cid in ("l2a", "l1b"):
        (CATALOG / cid / "README.md").write_text(collection_readme(cid))
    print("wrote catalog/README.md, catalog/l2a/README.md, catalog/l1b/README.md")


if __name__ == "__main__":
    main()

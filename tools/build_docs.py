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
BROWSER = "https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/wyvern-open-data/catalog.json"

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


def gb(size: int) -> str:
    return f"{size / 1e9:,.1f} GB"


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
    return [[f"`{k}`", gb(v)] for k, v in sorted(totals.items(), key=lambda kv: -kv[1])] + [
        ["**All declared**", gb(sum(totals.values()))]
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


def collection_readme(cid: str) -> str:
    collection_dir = CATALOG / cid
    collection = load(collection_dir / "collection.json")
    items = items_of(collection_dir)
    times = sorted(i["properties"]["datetime"] for i in items)
    styles = [a for a in collection["assets"].values() if "style" in a.get("roles", [])]
    related = sum(1 for i in items for link in i["links"] if link["rel"] == "related")

    parts = [
        f"# {collection['title']}",
        "",
        collection["description"],
        "",
        f"Open it in the [data browser]({BROWSER}), or read [AGENTS.md](./AGENTS.md)"
        " for recipes, join keys and quirks.",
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
        f" bands across the visible and near infrared.",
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
        parts += [
            "Wyvern files each scene under one or more applications and one spectral"
            " range. The mirror keeps those labels in each item's `keywords`:",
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
        f"Dragonette-001 records 23 bands from 503 nm to 799 nm (\"standard VNIR\")."
        f" Dragonette-002, -003 and -004 record 31 bands from 445 nm to 870 nm"
        f" (\"extended VNIR\"). Each satellite has its own band centres. Wyvern's"
        f" [spectral bands page]({BANDS}) says extended VNIR centres \"are within"
        f" +/- 1 nm from these values\" and that \"Individual satellites have"
        f" consistent band centre wavelengths\". The table gives the centre"
        f" wavelength and, in brackets, the full width at half maximum, both in nm,"
        f" as the item JSON states them for the satellites in this collection.",
        "",
        band_table(items),
        "",
        "In the item JSON these are `bands[].eo:center_wavelength` and"
        " `bands[].eo:full_width_half_max` on the `data` asset, in micrometres."
        " Band names such as `Band_503nm` encode the centre wavelength, rounded to the nanometre.",
        "",
        "## Files per scene",
        "",
        table(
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
        ),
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
        "SELECT year(datetime) AS year, count(*) AS scenes",
        f"FROM read_parquet('{PUBLIC}/{cid}/items.parquet')",
        "GROUP BY year",
        "ORDER BY year;",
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
        f"- Not orthorectified. Wyvern's guide says L2A has \"the same geometric"
        f" accuracy as Level-1B\" and the products \"are not orthorectified\". The"
        f" [product specifications]({SPECS}) give a geolocation accuracy over land"
        f" of \"25 m to 100 m (Dependent Upon Location)\" (CE90), so expect"
        f" offsets of several pixels against other imagery.",
        "- Signal to noise differs by satellite. The same page lists mean SNR"
        " over all bands of 91:1 (Dragonette-1), 97:1 (-2), 109:1 (-3) and 165:1"
        " (-4) as \"typical values, not guaranteed minimums\".",
        "- The scenes are a selection, not a survey: Wyvern chose them. Do not read"
        " coverage, frequency or absence of scenes as a property of the places.",
        "- Clouds are in the data. Use `eo:cloud_cover` to filter and the"
        " `data-mask` to drop cloudy pixels.",
        "- The `overview` and `thumbnail` PNGs carry no georeferencing.",
        "- The two band sets differ, so a 23-band and a 31-band scene cannot be"
        " stacked band for band. Match on wavelength, not band index.",
        "- wyvern-data.com rate-limits bursts with HTTP 429. See AGENTS.md.",
        "",
        LICENSE_SECTION,
        "## Provenance",
        "",
        f"The producer is [Wyvern Inc.](https://www.wyvern.space/). The source is"
        f" Wyvern's STAC catalog at <https://wyvern-odp.com/catalog.json>, which"
        f" files the L2A scenes by year and the L1B scenes in one collection, and"
        f" lists each scene again by application and spectral range."
        f" [tools/build.py]({REPO}/blob/main/tools/build.py) reads it and writes"
        f" one item per scene. The imagery is not copied: every asset href points"
        f" at Wyvern's server. The mirror changes the metadata only:",
        "",
        "- `license` is `CC-BY-4.0`, not `proprietary` (see License).",
        "- STAC 1.1: `eo:bands` and `raster:bands` merge into `bands`, and"
        " `proj:epsg` becomes `proj:code`.",
        "- Asset keys are short (`data`, `data-mask`, ...); the upstream titles stay."
        " The upstream `stac_metadata` asset becomes a `canonical` link and the"
        " ZIP an `alternate` link.",
        "- Classification classes get a `title`, and their descriptions name"
        " \"this band\" rather than the band, so one class list covers every band.",
        "- Wyvern's application and spectral-range groupings become `keywords`.",
        "- L1B and L2A items of the same capture link each other with `related`.",
        f"- The host provider is Portolan Mirrors (contact nissim@radiant.earth);"
        f" report problems in the [issue tracker]({REPO}/issues).",
        "",
        f"`updated` on this collection is the last sync, {collection.get('updated', 'not yet set')}.",
        "",
    ]
    return "\n".join(parts)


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
            f"[{c['id']}](./{cdir.name}/README.md)", c["title"], len(items),
            f"{t[0][:10]} to {t[1][:10]}",
        ])
    return "\n".join([
        f"# {root['title']}",
        "",
        root["description"],
        "",
        f"Browse it in the [data browser]({BROWSER}). The public root is"
        f" `{PUBLIC}/catalog.json`, and the human-readable page is <{HUMAN}>.",
        "",
        "## Collections",
        "",
        table(["Collection", "Title", "Scenes", "Captured"], rows),
        "",
        f"{total} items in all. Read each collection's README for its bands,"
        " files and limitations, and [AGENTS.md](./AGENTS.md) before you query.",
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
        " labels each L2A scene with the applications it suits (Agriculture,"
        " Coastal, Mining, Forestry, Disaster and others; see the l2a README).",
        "",
        f"They do not suit monitoring a place over time or mapping a region"
        f" wall to wall: the archive is {total} scenes chosen by Wyvern,"
        " not a systematic acquisition. The imagery is not orthorectified, so it"
        " is not fit for survey-grade positioning.",
        "",
        LICENSE_SECTION,
        "## Provenance and maintenance",
        "",
        f"A mirror of Wyvern's STAC catalog at <https://wyvern-odp.com/catalog.json>,"
        f" maintained in git at <{REPO}>. The imagery stays on Wyvern's servers."
        " This catalog publishes the STAC, an item index per collection, footprint"
        " tiles, styles and thumbnails. The repository README says how to rebuild"
        " and publish it.",
        "",
        f"Contact: nissim@radiant.earth, or open an issue at <{REPO}/issues>.",
        f"Last sync: {root.get('updated', 'not yet set')}.",
        "",
    ])


def main() -> None:
    (CATALOG / "README.md").write_text(root_readme())
    for cid in ("l2a", "l1b"):
        (CATALOG / cid / "README.md").write_text(collection_readme(cid))
    print("wrote catalog/README.md, catalog/l2a/README.md, catalog/l1b/README.md")


if __name__ == "__main__":
    main()

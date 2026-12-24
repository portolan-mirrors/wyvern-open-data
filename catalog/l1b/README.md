# Wyvern L1B top-of-atmosphere radiance scenes

The few Open Data Program scenes that Wyvern also publishes at Level-1B: top-of-atmosphere radiance in W⋅sr⁻¹⋅m⁻²⋅µm⁻¹, float32, on a north-up geographic WGS84 grid of about 5 m. No atmospheric correction is applied. Each item links one Cloud Optimized GeoTIFF on Wyvern's server, its masks, a preview and the delivery ZIP, and links the same capture in the [l2a](../l2a/collection.json) collection where one exists. See [AGENTS.md](./AGENTS.md) for recipes and quirks, and the [Wyvern processing levels guide](https://guide.wyvern.space/data-product-guide/technical-specifications/processing-levels/) for the method.

Open it in the [data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/wyvern-open-data/catalog.json), or read [AGENTS.md](./AGENTS.md) for recipes, join keys and quirks.

## What the data shows

Wyvern builds and flies the Dragonette hyperspectral satellites. Its [Open Data Program](https://www.wyvern.space/blog/wyvern-launches-open-data-program-to-provide-unrestricted-hyperspectral-data-access) gives away a selection of their scenes; the launch post lists "forests, wildfire events, pivot and row crop fields, coastal bathymetry, open pit mines, solar farms and well sites" among them. Each scene is a strip about 20 km wide ("Image Scene Swath Width At Nadir | 20 km (Fixed)", [product specifications](https://guide.wyvern.space/data-product-guide/technical-specifications/product-specifications)) at a ground sample distance of 5.2 to 5.3 m (`gsd`), with 23 or 31 narrow bands across the visible and near infrared.

Level-1B is top-of-atmosphere radiance. Wyvern's [processing levels guide](https://guide.wyvern.space/data-product-guide/technical-specifications/processing-levels/)
says L1B products "have been geometrically corrected to a map-projected north-up
Geographic WGS84 (EPSG:4326)" and are "radiometrically corrected to
top-of-atmosphere radiance". Values are `float32` radiance in
W⋅sr⁻¹⋅m⁻²⋅µm⁻¹ with no scale factor, and the pixel size is the angular
equivalent of 5 m at the scene centre. No atmospheric correction is applied:
use [l2a](../l2a/README.md) for surface reflectance.

This collection holds **6 scenes** captured between 2025-01-24 and 2025-12-15:

| Year | Dragonette-001 | Dragonette-002 | Dragonette-003 | Scenes |
|---|---|---|---|---|
| 2025 | 3 | 1 | 2 | 6 |
| **All** | 3 | 1 | 2 | 6 |

5 of these scenes also appear in [l2a](../l2a/README.md); each such item has a `related` link to the L2A item of the same capture.

## Bands

Dragonette-001 records 23 bands from 503 nm to 799 nm ("standard VNIR"). Dragonette-002, -003 and -004 record 31 bands from 445 nm to 870 nm ("extended VNIR"). Each satellite has its own band centres. Wyvern's [spectral bands page](https://guide.wyvern.space/data-product-guide/technical-specifications/spectral-bands) says extended VNIR centres "are within +/- 1 nm from these values" and that "Individual satellites have consistent band centre wavelengths". The table gives the centre wavelength and, in brackets, the full width at half maximum, both in nm, as the item JSON states them for the satellites in this collection.

| Band | Dragonette-001 | Dragonette-002 | Dragonette-003 |
|---|---|---|---|
| 1 | 503 (20.1) | 445 (17.8) | 445 (15.6) |
| 2 | 510 (20.4) | 465 (18.6) | 464 (16.2) |
| 3 | 519 (20.8) | 480 (19.2) | 480 (16.8) |
| 4 | 535 (21.4) | 489 (19.6) | 490 (17.2) |
| 5 | 549 (22.0) | 502 (20.1) | 503 (17.6) |
| 6 | 570 (22.8) | 509 (20.4) | 510 (17.9) |
| 7 | 584 (23.4) | 519 (20.8) | 519 (18.2) |
| 8 | 600 (24.0) | 534 (21.4) | 534 (18.7) |
| 9 | 614 (24.6) | 549 (22.0) | 550 (19.3) |
| 10 | 635 (25.4) | 569 (22.8) | 569 (19.9) |
| 11 | 649 (26.0) | 584 (23.4) | 585 (20.5) |
| 12 | 660 (26.4) | 600 (24.0) | 600 (21.0) |
| 13 | 669 (26.8) | 614 (24.6) | 614 (21.5) |
| 14 | 679 (27.2) | 635 (25.4) | 634 (22.2) |
| 15 | 690 (27.6) | 650 (26.0) | 650 (22.8) |
| 16 | 699 (28.0) | 660 (26.4) | 659 (23.1) |
| 17 | 711 (28.4) | 670 (26.8) | 669 (23.4) |
| 18 | 722 (28.9) | 680 (27.2) | 679 (23.8) |
| 19 | 734 (29.4) | 690 (27.6) | 689 (24.1) |
| 20 | 750 (30.0) | 700 (28.0) | 700 (24.5) |
| 21 | 764 (30.6) | 712 (28.5) | 712 (24.9) |
| 22 | 782 (31.3) | 721 (28.8) | 722 (25.3) |
| 23 | 799 (32.0) | 734 (29.4) | 734 (25.7) |
| 24 |  | 750 (30.0) | 749 (26.2) |
| 25 |  | 765 (30.6) | 764 (26.7) |
| 26 |  | 782 (31.3) | 781 (27.3) |
| 27 |  | 800 (32.0) | 799 (28.0) |
| 28 |  | 815 (32.6) | 814 (28.5) |
| 29 |  | 832 (33.3) | 832 (29.1) |
| 30 |  | 850 (34.0) | 849 (29.7) |
| 31 |  | 870 (34.8) | 869 (30.4) |

In the item JSON these are `bands[].eo:center_wavelength` and `bands[].eo:full_width_half_max` on the `data` asset, in micrometres. Band names such as `Band_503nm` encode the centre wavelength, rounded to the nanometre.

## Files per scene

| Asset or link | What it is | Host |
|---|---|---|
| `data` | The image: one Cloud Optimized GeoTIFF, one band per wavelength | wyvern-data.com |
| `data-mask` | [Usable data mask](https://guide.wyvern.space/data-product-guide/file-formats/usable-data-mask): clear, cloud, haze, cloud shadow (1 = present, 0 = not, 255 = nodata) | wyvern-data.com |
| `pixel-quality-mask` | [Pixel quality mask](https://guide.wyvern.space/data-product-guide/file-formats/pixel-quality-mask): one band per image band, 0 = no documented condition, 1 = interpolated, 255 = nodata | wyvern-data.com |
| `overview` | Full-resolution approximate true-colour PNG (not georeferenced) | wyvern-odp.com |
| `thumbnail` | Low-resolution approximate true-colour PNG | wyvern-odp.com |
| `alternate` link | Wyvern's delivery ZIP: the COG and every sidecar file | wyvern-data.com |
| `canonical` link | The same item in Wyvern's own STAC catalog | wyvern-odp.com |

Bytes declared in the items' `file:size` (the ZIPs declare none):

| Asset | Total |
|---|---|
| `data` | 30.7 GB |
| `overview` | 0.0 GB |
| `pixel-quality-mask` | 0.0 GB |
| `data-mask` | 0.0 GB |
| `thumbnail` | 0.0 GB |
| **All declared** | 30.8 GB |

## Quickstart

Count scenes by year from the item index with DuckDB:

```sql
SELECT year(datetime) AS year, count(*) AS scenes
FROM read_parquet('https://data.source.coop/portolan-mirrors/wyvern-open-data/l1b/items.parquet')
GROUP BY year
ORDER BY year;
```

[AGENTS.md](./AGENTS.md) has more recipes: scenes by satellite and band count, and the join to the L2A item of the same capture.

## Maps

[footprints.pmtiles](./footprints.pmtiles) holds each scene's footprint (layer `footprints`) and a centre point (layer `centres`) with the properties `id`, `datetime`, `year`, `platform`, `band_count`, `spectral_range`, `eo:cloud_cover`, `view:off_nadir` and `keywords`. The styles draw the centres below zoom 7 and the footprints from zoom 5:

- **Scenes by satellite**: Footprints and centre dots coloured by the Dragonette satellite that captured each scene.
- **Scenes by spectral range (23 or 31 bands)**: Standard VNIR (23 bands, Dragonette-001) against extended VNIR (31 bands, Dragonette-002 and -003).

The thumbnail shows the default style over the whole collection.

## Known limitations

- Not orthorectified. Wyvern's guide says L2A has "the same geometric accuracy as Level-1B" and the products "are not orthorectified". The [product specifications](https://guide.wyvern.space/data-product-guide/technical-specifications/product-specifications) give a geolocation accuracy over land of "25 m to 100 m (Dependent Upon Location)" (CE90), so expect offsets of several pixels against other imagery.
- Signal to noise differs by satellite. The same page lists mean SNR over all bands of 91:1 (Dragonette-1), 97:1 (-2), 109:1 (-3) and 165:1 (-4) as "typical values, not guaranteed minimums".
- The scenes are a selection, not a survey: Wyvern chose them. Do not read coverage, frequency or absence of scenes as a property of the places.
- Clouds are in the data. Use `eo:cloud_cover` to filter and the `data-mask` to drop cloudy pixels.
- The `overview` and `thumbnail` PNGs carry no georeferencing.
- The two band sets differ, so a 23-band and a 31-band scene cannot be stacked band for band. Match on wavelength, not band index.
- wyvern-data.com rate-limits bursts with HTTP 429. See AGENTS.md.

## License

CC BY 4.0 ([`CC-BY-4.0`](https://creativecommons.org/licenses/by/4.0/)).
Wyvern's [program post](https://www.wyvern.space/blog/wyvern-launches-open-data-program-to-provide-unrestricted-hyperspectral-data-access) puts the data "under the flexible public
release creative commons license (CC BY 4.0)". Each upstream item links the
[Wyvern EULA Public Release License](https://cdn.prod.website-files.com/69403d531a97ab3d1e6f464a/6995d427fbcb9c2b24ebb23c_Wyvern%20EULA%20Public%20Release%20License.pdf), which says:

> Wyvern grants to Customer or End Customer the Licensed Material under the
> terms and conditions of the Creative Commons Attribution 4.0 International
> (CC BY 4.0) license.

The same PDF asks for this notice on or next to the imagery and anything
derived from it: "© [YEAR] Wyvern Incorporated. All Rights Reserved." The
Wyvern name and logo stay Wyvern trademarks.

Wyvern's own STAC items set `license` to `proprietary` while their collections
say `CC-BY-4.0`. This mirror sets `CC-BY-4.0` on every item, from the grant
above, and keeps the link to the PDF.

## Provenance

The producer is [Wyvern Inc.](https://www.wyvern.space/). The source is Wyvern's STAC catalog at <https://wyvern-odp.com/catalog.json>, which files the L2A scenes by year and the L1B scenes in one collection, and lists each scene again by application and spectral range. [tools/build.py](https://github.com/portolan-mirrors/wyvern-open-data/blob/main/tools/build.py) reads it and writes one item per scene. The imagery is not copied: every asset href points at Wyvern's server. The mirror changes the metadata only:

- `license` is `CC-BY-4.0`, not `proprietary` (see License).
- STAC 1.1: `eo:bands` and `raster:bands` merge into `bands`, and `proj:epsg` becomes `proj:code`.
- Asset keys are short (`data`, `data-mask`, ...); the upstream titles stay. The upstream `stac_metadata` asset becomes a `canonical` link and the ZIP an `alternate` link.
- Classification classes get a `title`, and their descriptions name "this band" rather than the band, so one class list covers every band.
- Wyvern's application and spectral-range groupings become `keywords`.
- L1B and L2A items of the same capture link each other with `related`.
- The host provider is Portolan Mirrors (contact nissim@radiant.earth); report problems in the [issue tracker](https://github.com/portolan-mirrors/wyvern-open-data/issues).

`updated` on this collection is the last sync, 2026-12-24T17:10:51Z.

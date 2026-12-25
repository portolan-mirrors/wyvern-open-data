# Wyvern L1B top-of-atmosphere radiance scenes

**[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/wyvern-open-data/l1b/collection.json) · [Source repository](https://github.com/portolan-mirrors/wyvern-open-data) · [Report a problem](https://github.com/portolan-mirrors/wyvern-open-data/issues) · [Hosting repository](https://source.coop/portolan-mirrors/wyvern-open-data)**

The few Open Data Program scenes that Wyvern also publishes at Level-1B: top-of-atmosphere radiance in W⋅sr⁻¹⋅m⁻²⋅µm⁻¹, float32, on a north-up geographic WGS84 grid of about 5 m. No atmospheric correction is applied. Each item links one Cloud Optimized GeoTIFF on Wyvern's server, its masks, a preview and the delivery ZIP, and links the same capture in the [l2a](../l2a/collection.json) collection where one exists. See [AGENTS.md](./AGENTS.md) for recipes and quirks, and the [Wyvern processing levels guide](https://guide.wyvern.space/data-product-guide/technical-specifications/processing-levels/) for the method.

Read [AGENTS.md](./AGENTS.md) for recipes, join keys and quirks, and the [catalog README](../README.md) for what the program is, the files of each scene, the license and the limitations every collection shares.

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

Centre wavelength and, in brackets, full width at half maximum, in nm, for each satellite in this collection, as its item JSON states them:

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

## Size

Bytes declared in the items' `file:size` (the ZIPs declare none):

| Asset | Total |
|---|---|
| `data` | 30.7 GB |
| `overview` | 44.8 MB |
| `pixel-quality-mask` | 15.0 MB |
| `data-mask` | 7.2 MB |
| `thumbnail` | 3.3 MB |
| **All declared** | 30.8 GB |

## Quickstart

Count scenes by year from the item index with DuckDB:

```sql
SELECT year(datetime AT TIME ZONE 'UTC') AS year, count(*) AS scenes
FROM read_parquet('https://data.source.coop/portolan-mirrors/wyvern-open-data/l1b/items.parquet')
GROUP BY year
ORDER BY year;
```

It returns (generated from the same items at the last sync; years are UTC):

| year | scenes |
|---|---|
| 2025 | 6 |

Every item's `license` is `CC-BY-4.0`; this returns 0:

```sql
SELECT count(*) AS not_cc_by
FROM read_parquet('https://data.source.coop/portolan-mirrors/wyvern-open-data/l1b/items.parquet')
WHERE license <> 'CC-BY-4.0';
```

[AGENTS.md](./AGENTS.md) has more recipes: scenes by satellite and band count, and the join to the L2A item of the same capture.

## Maps

[footprints.pmtiles](./footprints.pmtiles) holds each scene's footprint (layer `footprints`) and a centre point (layer `centres`) with the properties `id`, `datetime`, `year`, `platform`, `band_count`, `spectral_range`, `eo:cloud_cover`, `view:off_nadir` and `keywords`. [footprints.parquet](./footprints.parquet) holds the same footprints and properties as GeoParquet, one row per scene. The styles draw the centres below zoom 7 and the footprints from zoom 5:

- **Scenes by satellite**: Footprints and centre dots coloured by the Dragonette satellite that captured each scene.
- **Scenes by spectral range (23 or 31 bands)**: Standard VNIR (23 bands, Dragonette-001) against extended VNIR (31 bands, Dragonette-002 and -003).

The thumbnail shows the default style over the whole collection.

## Known limitations

- Not atmospherically corrected: radiance includes the atmosphere's contribution, so values from scenes under different skies are not comparable as surface signal. Use [l2a](../l2a/README.md) for that.
- Geographic coordinates: each scene's pixel size in degrees is chosen to be about 5 m by 5 m on the ground at the scene centre, so the two angular sizes differ away from the equator and the ground size drifts across a scene. Measure distances in metres after reprojecting.
- 5 of 6 scenes have an L2A twin; the others exist only as radiance.

The [catalog README](../README.md#known-limitations) lists the limitations both collections share: geolocation accuracy, signal to noise, Wyvern's choice of scenes, clouds, and the rate limit.

## Provenance

Built by [tools/build.py](https://github.com/portolan-mirrors/wyvern-open-data/blob/main/tools/build.py) from [This collection in Wyvern's own STAC catalog](https://wyvern-odp.com/l1b/collection.json). The catalog README lists what the mirror changes in Wyvern's metadata.

`updated` on this collection is the last sync, 2026-12-24T17:37:42Z.

# Wyvern L2A surface reflectance scenes

**[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/wyvern-open-data/l2a/collection.json) · [Source repository](https://github.com/portolan-mirrors/wyvern-open-data) · [Report a problem](https://github.com/portolan-mirrors/wyvern-open-data/issues) · [Hosting repository](https://source.coop/portolan-mirrors/wyvern-open-data)**

Hyperspectral scenes from Wyvern's Dragonette satellites, processed to Level-2A surface reflectance: atmospherically corrected and reprojected to UTM at 5 m pixels. Each item links one Cloud Optimized GeoTIFF on Wyvern's server with 23 bands (Dragonette-001) or 31 bands (Dragonette-002, -003 and -004) between 445 nm and 870 nm, plus a usable-data mask, a per-band pixel quality mask, a true-colour preview and the delivery ZIP. The band wavelengths are in each data asset's `bands`. Query every scene at once through [items.parquet](./items.parquet). See [AGENTS.md](./AGENTS.md) for recipes and quirks, and the [Wyvern processing levels guide](https://guide.wyvern.space/data-product-guide/technical-specifications/processing-levels/) for the method.

Read [AGENTS.md](./AGENTS.md) for recipes, join keys and quirks, and the [catalog README](../README.md) for what the program is, the files of each scene, the license and the limitations every collection shares.

Level-2A is surface reflectance. Wyvern's [processing levels guide](https://guide.wyvern.space/data-product-guide/technical-specifications/processing-levels/)
says L2A products "have undergone atmospheric correction and reprojection to a
projected map coordinate system". The correction uses "the 6S radiative transfer
model and VIIRS provided atmospheric data", and falls back to "forecasted
atmospheric parameters" when VIIRS data is missing. Pixels are UTM / WGS84 at
5 m. Values are `uint16` reflectance scaled by 0.0001 (the `raster:scale` of
each band), with 65535 as nodata.

This collection holds **157 scenes** captured between 2024-05-06 and 2026-10-29:

| Year | Dragonette-001 | Dragonette-002 | Dragonette-003 | Dragonette-004 | Scenes |
|---|---|---|---|---|---|
| 2024 | 36 |  | 7 |  | 43 |
| 2025 | 35 | 17 | 26 | 20 | 98 |
| 2026 | 1 | 2 | 3 | 10 | 16 |
| **All** | 72 | 19 | 36 | 30 | 157 |

Wyvern files each scene under one spectral range and most under one or more applications; 1 scene has no application label. The mirror keeps those labels in each item's `keywords`:

| Keyword (Wyvern's label) | Scenes |
|---|---|
| Extended VNIR | 85 |
| Standard VNIR | 72 |
| Coastal | 55 |
| Spatio Temporal | 49 |
| Agriculture | 48 |
| Forestry | 26 |
| Mining | 22 |
| Disaster | 20 |
| Energy | 15 |
| Peace & Security | 12 |
| Clouds | 8 |
| Rocx | 6 |
| Urban | 4 |

A scene can carry several application labels, so the counts add up to more than the scene total. Wyvern does not define the labels beyond their names.

## Bands

Centre wavelength and, in brackets, full width at half maximum, in nm, for each satellite in this collection, as its item JSON states them:

| Band | Dragonette-001 | Dragonette-002 | Dragonette-003 | Dragonette-004 |
|---|---|---|---|---|
| 1 | 503 (20.1) | 445 (17.8) | 445 (15.6) | 444 (15.5) |
| 2 | 510 (20.4) | 465 (18.6) | 464 (16.2) | 464 (16.2) |
| 3 | 519 (20.8) | 480 (19.2) | 480 (16.8) | 480 (16.8) |
| 4 | 535 (21.4) | 489 (19.6) | 490 (17.2) | 490 (17.2) |
| 5 | 549 (22.0) | 502 (20.1) | 503 (17.6) | 503 (17.6) |
| 6 | 570 (22.8) | 509 (20.4) | 510 (17.9) | 510 (17.9) |
| 7 | 584 (23.4) | 519 (20.8) | 519 (18.2) | 520 (18.2) |
| 8 | 600 (24.0) | 534 (21.4) | 534 (18.7) | 535 (18.7) |
| 9 | 614 (24.6) | 549 (22.0) | 550 (19.3) | 549 (19.2) |
| 10 | 635 (25.4) | 569 (22.8) | 569 (19.9) | 569 (19.9) |
| 11 | 649 (26.0) | 584 (23.4) | 585 (20.5) | 584 (20.4) |
| 12 | 660 (26.4) | 600 (24.0) | 600 (21.0) | 600 (21.0) |
| 13 | 669 (26.8) | 614 (24.6) | 614 (21.5) | 615 (21.5) |
| 14 | 679 (27.2) | 635 (25.4) | 634 (22.2) | 634 (22.2) |
| 15 | 690 (27.6) | 650 (26.0) | 650 (22.8) | 650 (22.8) |
| 16 | 699 (28.0) | 660 (26.4) | 659 (23.1) | 659 (23.1) |
| 17 | 711 (28.4) | 670 (26.8) | 669 (23.4) | 669 (23.4) |
| 18 | 722 (28.9) | 680 (27.2) | 679 (23.8) | 680 (23.8) |
| 19 | 734 (29.4) | 690 (27.6) | 689 (24.1) | 690 (24.2) |
| 20 | 750 (30.0) | 700 (28.0) | 700 (24.5) | 699 (24.5) |
| 21 | 764 (30.6) | 712 (28.5) | 712 (24.9) | 711 (24.9) |
| 22 | 782 (31.3) | 721 (28.8) | 722 (25.3) | 722 (25.3) |
| 23 | 799 (32.0) | 734 (29.4) | 734 (25.7) | 735 (25.7) |
| 24 |  | 750 (30.0) | 749 (26.2) | 750 (26.3) |
| 25 |  | 765 (30.6) | 764 (26.7) | 765 (26.8) |
| 26 |  | 782 (31.3) | 781 (27.3) | 782 (27.4) |
| 27 |  | 800 (32.0) | 799 (28.0) | 799 (28.0) |
| 28 |  | 815 (32.6) | 814 (28.5) | 815 (28.5) |
| 29 |  | 832 (33.3) | 832 (29.1) | 832 (29.1) |
| 30 |  | 850 (34.0) | 849 (29.7) | 850 (29.8) |
| 31 |  | 870 (34.8) | 869 (30.4) | 870 (30.5) |

## Size

Bytes declared in the items' `file:size` (the ZIPs declare none):

| Asset | Total |
|---|---|
| `data` | 332.9 GB |
| `overview` | 1.2 GB |
| `pixel-quality-mask` | 338.4 MB |
| `data-mask` | 172.4 MB |
| `thumbnail` | 90.6 MB |
| **All declared** | 334.8 GB |

## Quickstart

Count scenes by year from the item index with DuckDB:

```sql
SELECT year(datetime AT TIME ZONE 'UTC') AS year, count(*) AS scenes
FROM read_parquet('https://data.source.coop/portolan-mirrors/wyvern-open-data/l2a/items.parquet')
GROUP BY year
ORDER BY year;
```

It returns (generated from the same items at the last sync; years are UTC):

| year | scenes |
|---|---|
| 2024 | 43 |
| 2025 | 98 |
| 2026 | 16 |

Every item's `license` is `CC-BY-4.0`; this returns 0:

```sql
SELECT count(*) AS not_cc_by
FROM read_parquet('https://data.source.coop/portolan-mirrors/wyvern-open-data/l2a/items.parquet')
WHERE license <> 'CC-BY-4.0';
```

[AGENTS.md](./AGENTS.md) has more recipes: band selection by wavelength, application keywords, a point search, and reading one band window of reflectance from a COG with rasterio.

## Maps

[footprints.pmtiles](./footprints.pmtiles) holds each scene's footprint (layer `footprints`) and a centre point (layer `centres`) with the properties `id`, `datetime`, `year`, `platform`, `band_count`, `spectral_range`, `eo:cloud_cover`, `view:off_nadir` and `keywords`. [footprints.parquet](./footprints.parquet) holds the same footprints and properties as GeoParquet, one row per scene. The styles draw the centres below zoom 7 and the footprints from zoom 5:

- **Scenes by year of capture**: Footprints and centre dots coloured by the year Wyvern captured each scene.
- **Scenes by spectral range (23 or 31 bands)**: Standard VNIR (23 bands, Dragonette-001) against extended VNIR (31 bands, Dragonette-002, -003 and -004).
- **Scenes by cloud cover**: Footprints and centre dots stepped by the scene's eo:cloud_cover percentage.

The thumbnail shows the default style over the whole collection.

## Known limitations

- Not orthorectified. Wyvern's [processing levels guide](https://guide.wyvern.space/data-product-guide/technical-specifications/processing-levels/) says L2A has "the same geometric accuracy as Level-1B"; see the catalog-wide geolocation figure below.
- Where VIIRS atmospheric data is missing, the correction uses "forecasted atmospheric parameters" (same guide). The items do not say which scenes used the fallback.

The [catalog README](../README.md#known-limitations) lists the limitations both collections share: geolocation accuracy, signal to noise, Wyvern's choice of scenes, clouds, and the rate limit.

## Provenance

Built by [tools/build.py](https://github.com/portolan-mirrors/wyvern-open-data/blob/main/tools/build.py) from [Wyvern's year catalog, which files these scenes in one collection per year](https://wyvern-odp.com/year/catalog.json), [Wyvern's 2024 collection](https://wyvern-odp.com/year/2024/collection.json), [Wyvern's 2025 collection](https://wyvern-odp.com/year/2025/collection.json), [Wyvern's 2026 collection](https://wyvern-odp.com/year/2026/collection.json). The catalog README lists what the mirror changes in Wyvern's metadata.

`updated` on this collection is the last sync, 2026-12-24T17:32:29Z.

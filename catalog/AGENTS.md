# AGENTS.md: Wyvern Open Data Program hyperspectral imagery

Every claim here is quoted from a source or measured from the data. Where a
number can change, this file gives the query instead of the number.

## What this catalog holds

The public root is
`https://data.source.coop/portolan-mirrors/wyvern-open-data/catalog.json`.
It mirrors Wyvern's STAC at `https://wyvern-odp.com/catalog.json`, one item
per scene, in two collections:

- [l2a](./l2a/AGENTS.md): surface reflectance, `uint16` scaled by 0.0001, UTM.
  This is the collection to use for analysis.
- [l1b](./l1b/AGENTS.md): top-of-atmosphere radiance, `float32`, EPSG:4326.
  A handful of scenes; most of them are also in l2a.

The imagery is not in this bucket. Every `data`, `data-mask` and
`pixel-quality-mask` href points at `wyvern-data.com`, and `overview` and
`thumbnail` at `wyvern-odp.com`. This bucket holds the STAC, one
`items.parquet` per collection, `footprints.parquet` and `footprints.pmtiles`, styles and
thumbnails.

## Find scenes without walking the STAC

Each collection's `items.parquet` is stac-geoparquet: one row per item, item
properties as top-level columns, `assets` as a struct. Count scenes by
collection and year:

```sql
SELECT collection, year(datetime AT TIME ZONE 'UTC') AS year, count(*) AS scenes
FROM read_parquet([
  'https://data.source.coop/portolan-mirrors/wyvern-open-data/l2a/items.parquet',
  'https://data.source.coop/portolan-mirrors/wyvern-open-data/l1b/items.parquet'
], union_by_name = true)
GROUP BY ALL
ORDER BY ALL;
```

`union_by_name` matters: the two files do not have identical columns (l1b
items carry no `keywords`).

## Join keys

- `id` is unique across the catalog. It ends in `_l2a` or `_l1b`. Strip the
  suffix to match the two levels of one capture; the collection guides show
  the join. Items of one capture also link each other with `rel: related`.
- There is no other key. Scenes do not join to each other by place; use
  `bbox` or `geometry` for that.

## Quirks that produce silently wrong answers

- **Band index is not wavelength.** Dragonette-001 has 23 bands starting at
  503 nm; the other satellites have 31 starting near 445 nm. Band 1 of one is
  not band 1 of the other. Select bands by `bands[].eo:center_wavelength`
  (micrometres) on the `data` asset.
- **Scale the L2A values.** Multiply by the band's `raster:scale` (0.0001) to
  get reflectance. 65535 is nodata. L1B needs no scale; its nodata is in each
  band's `nodata`.
- **Years are UTC.** `datetime` in `items.parquet` is a timestamp with time
  zone, and DuckDB's `year(datetime)` uses the session time zone: west of UTC
  a scene captured early on 1 January falls in the year before. Write
  `year(datetime AT TIME ZONE 'UTC')`, as the recipes do.
- **Rate limits.** `wyvern-data.com` sits behind Cloudflare and answers bursts
  with HTTP 429 and `Retry-After: 120`. In testing on 2026-12-24 it allowed
  about one request a minute after a burst, and any request during the block
  extends it. For GDAL set `GDAL_HTTP_MAX_RETRY` and
  `GDAL_HTTP_RETRY_DELAY=130`, and read few files at a time.
- **Browsers cannot range-read the large COGs.** A request to
  `wyvern-data.com` that carries an `Origin` header, as every browser request
  does, gets HTTP 200 and the whole file for a multi-gigabyte COG, even with a
  `Range` header. Without `Origin` (GDAL, curl, Python) the same request gets
  206. Small files such as the masks answer 206 either way. So read the imagery
  from a script, not a web map.
- **The upstream item license is wrong.** Wyvern's own items say
  `proprietary`; the licence PDF they link grants CC BY 4.0. This mirror says
  `CC-BY-4.0`. If you read the upstream item through the `canonical` link, do
  not copy its `license`.
- **`keywords` are Wyvern's groupings**, not a classification of the pixels.
  Wyvern files a scene under applications such as `Agriculture` or `Mining`,
  and under `Standard VNIR` or `Extended VNIR`.

## Attribution

CC BY 4.0. Wyvern's licence PDF asks for "© [YEAR] Wyvern Incorporated. All
Rights Reserved." on or next to the imagery and its derivatives.

## Structure

`catalog.json` → `l2a/collection.json`, `l1b/collection.json` →
`<collection>/<id>/<id>.json`. Links are relative except the root `self`.
The metadata is built from [the repository](https://github.com/portolan-mirrors/wyvern-open-data)
by `tools/build.py`; report problems in its issue tracker.

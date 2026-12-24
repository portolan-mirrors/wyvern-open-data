# AGENTS.md: l1b (Wyvern L1B top-of-atmosphere radiance)

Read the [catalog guide](../AGENTS.md) first for the rate limit, the
browser range problem and the band-index trap. This file covers what is
specific to L1B.

## The data

- One item per scene. The index is
  `https://data.source.coop/portolan-mirrors/wyvern-open-data/l1b/items.parquet`.
- `assets.data` is a COG of top-of-atmosphere radiance, `float32`, unit
  `W⋅sr-1⋅m-2⋅µm-1` (each band's `unit`), no scale factor. Nodata is in each
  band's `nodata`.
- CRS: EPSG:4326 (`proj:code`). Wyvern's
  [processing levels guide](https://guide.wyvern.space/data-product-guide/technical-specifications/processing-levels/)
  says the pixel size is "the angular degree equivalents of 5 m x 5 m at the
  latitude of the image center", so pixels are not square in degrees and
  their size differs from scene to scene. Do not compute areas from pixel
  counts in degrees.
- No atmospheric correction. For reflectance use [l2a](../l2a/AGENTS.md).
- No `keywords`: Wyvern files only its L2A scenes under applications and
  spectral ranges.

## Recipes

Every query below was run against the published files.

Scenes by satellite and band count:

```sql
SELECT platform, len(assets.data.bands) AS bands, count(*) AS scenes
FROM read_parquet('https://data.source.coop/portolan-mirrors/wyvern-open-data/l1b/items.parquet')
GROUP BY ALL
ORDER BY ALL;
```

Pair each L1B scene with the L2A item of the same capture. The ids differ only
in the level suffix:

```sql
SELECT b.id AS l1b_id, a.id AS l2a_id, a."eo:cloud_cover"
FROM read_parquet('https://data.source.coop/portolan-mirrors/wyvern-open-data/l1b/items.parquet') b
JOIN read_parquet('https://data.source.coop/portolan-mirrors/wyvern-open-data/l2a/items.parquet') a
  ON regexp_replace(b.id, '_l1b$', '') = regexp_replace(a.id, '_l2a$', '');
```

An L1B scene with no row here has no L2A twin in the program. Find it with a
`LEFT JOIN` and `a.id IS NULL`.

## Provenance

Built by `tools/build.py` in
[portolan-mirrors/wyvern-open-data](https://github.com/portolan-mirrors/wyvern-open-data)
from the `l1b/` collection of Wyvern's STAC. The README lists every change the
mirror makes to Wyvern's items.

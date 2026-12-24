# AGENTS.md: l2a (Wyvern L2A surface reflectance)

Read the [catalog guide](../AGENTS.md) first for the rate limit, the
browser range problem and the band-index trap. This file covers what is
specific to L2A.

## The data

- One item per scene, `<id>/<id>.json`. The index is
  `https://data.source.coop/portolan-mirrors/wyvern-open-data/l2a/items.parquet`.
- `assets.data` is a COG of surface reflectance, one band per wavelength,
  `uint16`, nodata 65535, `raster:scale` 0.0001 (from the item JSON). Wyvern's
  [processing levels guide](https://guide.wyvern.space/data-product-guide/technical-specifications/processing-levels/)
  says the correction uses "the 6S radiative transfer model and VIIRS provided
  atmospheric data".
- CRS: each scene is in its own UTM zone (`proj:code`, for example
  `EPSG:32755`), at 5 m pixels. `bbox` and `geometry` in the STAC are
  WGS84 longitude and latitude. Reproject before you mosaic two scenes from
  different zones.
- `assets.data-mask`: four `uint8` bands, clear, cloud, haze, cloud shadow,
  each 1 = present, 0 = not, 255 = nodata ([Wyvern's mask page](https://guide.wyvern.space/data-product-guide/file-formats/usable-data-mask)).
  Band 1 is clear only where the other three are not set.
- `assets.pixel-quality-mask`: one `uint8` band per image band; 1 marks an
  interpolated pixel. The class list is in `item_assets` on the collection.
- `keywords`: Wyvern's application labels plus `Standard VNIR` or
  `Extended VNIR`.

## Recipes

Every query below was run against the published files.

Scenes by year (the count the catalog was built to answer):

```sql
SELECT year(datetime AT TIME ZONE 'UTC') AS year, count(*) AS scenes
FROM read_parquet('https://data.source.coop/portolan-mirrors/wyvern-open-data/l2a/items.parquet')
GROUP BY year
ORDER BY year;
```

Cloud-free scenes that have a band near 865 nm, with that band's name. The
`list_filter` keeps the test on wavelength, so it works for both band sets:

```sql
SELECT id, platform, "eo:cloud_cover",
       list_filter(assets.data.bands,
                   lambda b: b."eo:center_wavelength" BETWEEN 0.86 AND 0.875)[1].name AS nir_band,
       assets.data.href
FROM read_parquet('https://data.source.coop/portolan-mirrors/wyvern-open-data/l2a/items.parquet')
WHERE "eo:cloud_cover" < 1
  AND len(list_filter(assets.data.bands,
                      lambda b: b."eo:center_wavelength" BETWEEN 0.86 AND 0.875)) > 0
ORDER BY datetime DESC
LIMIT 5;
```

Dragonette-001 scenes return no row here: their last band is 799 nm.

Scenes Wyvern files under an application, here mining:

```sql
SELECT id, datetime::DATE AS date, platform, keywords
FROM read_parquet('https://data.source.coop/portolan-mirrors/wyvern-open-data/l2a/items.parquet')
WHERE list_contains(keywords, 'Mining')
ORDER BY datetime;
```

Scenes whose bounding box covers a point (longitude 144.5, latitude -38.2, near
Geelong, Australia). `bbox` is a struct, so no spatial extension is needed:

```sql
SELECT id, datetime::DATE AS date, "eo:cloud_cover"
FROM read_parquet('https://data.source.coop/portolan-mirrors/wyvern-open-data/l2a/items.parquet')
WHERE bbox.xmin <= 144.5 AND bbox.xmax >= 144.5
  AND bbox.ymin <= -38.2 AND bbox.ymax >= -38.2;
```

Read reflectance at the band nearest 660 nm from a 256 x 256 window in the
middle of one scene with rasterio. It reads a few tiles, not the 3 GB file,
and prints `Band_659nm EPSG:32755 0.111`. Expect it to spend minutes waiting
out HTTP 429 answers (see the root AGENTS.md):

```python
import json
import urllib.request

import rasterio
from rasterio.windows import Window

ITEM = (
    "https://data.source.coop/portolan-mirrors/wyvern-open-data/l2a/"
    "wyvern_dragonette-003_20250319T000402_d5ebab06_l2a/"
    "wyvern_dragonette-003_20250319T000402_d5ebab06_l2a.json"
)
item = json.load(urllib.request.urlopen(ITEM))
data = item["assets"]["data"]
index = min(
    range(len(data["bands"])),
    key=lambda i: abs(data["bands"][i]["eo:center_wavelength"] - 0.66),
)
band = data["bands"][index]

env = rasterio.Env(
    GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
    GDAL_HTTP_MAX_RETRY="5",
    GDAL_HTTP_RETRY_DELAY="130",
)
with env, rasterio.open(data["href"]) as src:
    window = Window(src.width // 2 - 128, src.height // 2 - 128, 256, 256)
    dn = src.read(index + 1, window=window, masked=True)

reflectance = dn * band["raster:scale"] + band["raster:offset"]
print(band["name"], src.crs, round(float(reflectance.mean()), 4))
```

## Related collections

[l1b](../l1b/AGENTS.md) holds top-of-atmosphere radiance for a few of these
captures. Its guide has the join on `id`.

## Provenance

Built by `tools/build.py` in
[portolan-mirrors/wyvern-open-data](https://github.com/portolan-mirrors/wyvern-open-data)
from the `year/<yyyy>/` collections of Wyvern's STAC. The README lists every
change the mirror makes to Wyvern's items.

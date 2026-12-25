# Wyvern Open Data Program hyperspectral imagery

**[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/wyvern-open-data/catalog.json) · [Source repository](https://github.com/portolan-mirrors/wyvern-open-data) · [Report a problem](https://github.com/portolan-mirrors/wyvern-open-data/issues) · [Hosting repository](https://source.coop/portolan-mirrors/wyvern-open-data)**

A mirror of the [Wyvern Open Data Program](https://www.wyvern.space/blog/wyvern-launches-open-data-program-to-provide-unrestricted-hyperspectral-data-access): free 5.3 m visible and near-infrared hyperspectral scenes from Wyvern's Dragonette satellites, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The scenes stay on Wyvern's servers as Cloud Optimized GeoTIFFs. This catalog adds STAC 1.1 items with the band wavelengths, a GeoParquet index per collection, and a footprint map. Two collections: [l2a](./l2a/collection.json) (surface reflectance) and [l1b](./l1b/collection.json) (top-of-atmosphere radiance). Read [AGENTS.md](./AGENTS.md) before you query it.

The public root is `https://data.source.coop/portolan-mirrors/wyvern-open-data/catalog.json`. Read [AGENTS.md](./AGENTS.md) before you query.

## Collections

| Collection | Title | Scenes | Captured | Docs |
|---|---|---|---|---|
| [l2a](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/wyvern-open-data/l2a/collection.json) | Wyvern L2A surface reflectance scenes | 157 | 2024-05-06 to 2026-10-29 | [README](./l2a/README.md) |
| [l1b](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/wyvern-open-data/l1b/collection.json) | Wyvern L1B top-of-atmosphere radiance scenes | 6 | 2025-01-24 to 2025-12-15 | [README](./l1b/README.md) |

163 items in all.

## What the data shows

Wyvern builds and flies the Dragonette hyperspectral satellites. Its [Open Data Program](https://www.wyvern.space/blog/wyvern-launches-open-data-program-to-provide-unrestricted-hyperspectral-data-access) gives away a selection of their scenes; the launch post lists "forests, wildfire events, pivot and row crop fields, coastal bathymetry, open pit mines, solar farms and well sites" among them. Each scene is a strip about 20 km wide ("Image Scene Swath Width At Nadir | 20 km (Fixed)", [product specifications](https://guide.wyvern.space/data-product-guide/technical-specifications/product-specifications)) at a ground sample distance of 5.2 to 5.3 m (`gsd`), with 23 or 31 narrow bands across the visible and near infrared. Each capture is offered as top-of-atmosphere radiance (L1B), surface reflectance (L2A), or both.

Dragonette-001 records 23 bands from 503 nm to 799 nm ("standard VNIR"). Dragonette-002, -003 and -004 record 31 bands from 445 nm to 870 nm ("extended VNIR"). Wyvern's [spectral bands page](https://guide.wyvern.space/data-product-guide/technical-specifications/spectral-bands) says extended VNIR centres "are within +/- 1 nm from these values" and that "Individual satellites have consistent band centre wavelengths". In the item JSON they are `bands[].eo:center_wavelength` and `bands[].eo:full_width_half_max` on the `data` asset, in micrometres. Band names such as `Band_503nm` encode the centre wavelength, rounded to the nanometre. Each collection README tables the bands of its satellites.

Every scene has these files:

| Asset or link | What it is | Host |
|---|---|---|
| `data` | The image: one Cloud Optimized GeoTIFF, one band per wavelength | wyvern-data.com |
| `data-mask` | [Usable data mask](https://guide.wyvern.space/data-product-guide/file-formats/usable-data-mask): clear, cloud, haze, cloud shadow (1 = present, 0 = not, 255 = nodata) | wyvern-data.com |
| `pixel-quality-mask` | [Pixel quality mask](https://guide.wyvern.space/data-product-guide/file-formats/pixel-quality-mask): one band per image band, 0 = no documented condition, 1 = interpolated, 255 = nodata | wyvern-data.com |
| `overview` | Full-resolution approximate true-colour PNG (not georeferenced) | wyvern-odp.com |
| `thumbnail` | Low-resolution approximate true-colour PNG | wyvern-odp.com |
| `alternate` link | Wyvern's delivery ZIP: the COG and every sidecar file | wyvern-data.com |
| `canonical` link | The same item in Wyvern's own STAC catalog | wyvern-odp.com |

## Who should use it

Researchers, students and analysts who want to try spaceborne hyperspectral imagery without a purchase or a sign-up. Wyvern's [program post](https://www.wyvern.space/blog/wyvern-launches-open-data-program-to-provide-unrestricted-hyperspectral-data-access) says the program aims "to help accelerate testing and adoption of data for transformative applications across industry, government, and academia". The scenes suit method development: spectral indices, unmixing, classification of crops, minerals or water, and comparison with multispectral sensors. Wyvern labels most L2A scenes with the applications they suit (Agriculture, Coastal, Mining, Forestry, Disaster and others; see the l2a README).

They do not suit monitoring a place over time or mapping a region wall to wall: the archive is 163 scenes chosen by Wyvern, not a systematic acquisition. The imagery is not orthorectified, so it is not fit for survey-grade positioning.

## Known limitations

- Not orthorectified. The [product specifications](https://guide.wyvern.space/data-product-guide/technical-specifications/product-specifications) give a geolocation accuracy over land of "25 m to 100 m (Dependent Upon Location)" (CE90), so expect offsets of several pixels against other imagery.
- Signal to noise differs by satellite. The same page lists mean SNR over all bands of 91:1 (Dragonette-1), 97:1 (-2), 109:1 (-3) and 165:1 (-4) as "typical values, not guaranteed minimums". The items carry no per-scene uncertainty.
- The scenes are a selection, not a survey: Wyvern chose them. Do not read coverage, frequency or absence of scenes as a property of the places.
- Clouds are in the data. Use `eo:cloud_cover` to filter and the `data-mask` to drop cloudy pixels.
- The `overview` and `thumbnail` PNGs carry no georeferencing, and no collection has an overview mosaic: the scenes are 20 km strips scattered over the world.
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

## Provenance and maintenance

The producer is [Wyvern Inc.](https://www.wyvern.space/). This is a mirror of Wyvern's STAC catalog at <https://wyvern-odp.com/catalog.json>, which files the L2A scenes by year and the L1B scenes in one collection, and lists each L2A scene again by spectral range and most by application. It is maintained in git at <https://github.com/portolan-mirrors/wyvern-open-data>, whose README says how to rebuild and publish it and how a daily job follows new scenes. The imagery stays on Wyvern's servers. This catalog publishes the STAC, an item index per collection, the scene footprints as GeoParquet and as vector tiles, styles and thumbnails, and changes Wyvern's metadata only like this:

- `license` is `CC-BY-4.0`, not `proprietary` (see License).
- STAC 1.1: `eo:bands` and `raster:bands` merge into `bands`, and `proj:epsg` becomes `proj:code`.
- Asset keys are short (`data`, `data-mask`, ...). The upstream titles stay, except that the `data` asset is titled by level ("Surface reflectance COG (L2A)", "Top-of-atmosphere radiance COG (L1B)"). The upstream `stac_metadata` asset becomes a `canonical` link and the ZIP an `alternate` link.
- Classification classes get a `title`, and their descriptions name "this band" rather than the band, so one class list covers every band.
- Wyvern's application and spectral-range groupings become `keywords`.
- L1B and L2A items of the same capture link each other with `related`.
- Wyvern stays the licensor, producer and processor. Each item and collection adds Portolan Mirrors as the `host` provider (contact nissim@radiant.earth), replacing any host entry upstream.

Contact: nissim@radiant.earth, or open an issue at <https://github.com/portolan-mirrors/wyvern-open-data/issues>.
Last sync: 2026-12-24T17:37:42Z.

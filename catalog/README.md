# Wyvern Open Data Program hyperspectral imagery

A mirror of the [Wyvern Open Data Program](https://www.wyvern.space/blog/wyvern-launches-open-data-program-to-provide-unrestricted-hyperspectral-data-access): free 5.3 m visible and near-infrared hyperspectral scenes from Wyvern's Dragonette satellites, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The scenes stay on Wyvern's servers as Cloud Optimized GeoTIFFs. This catalog adds STAC 1.1 items with the band wavelengths, a GeoParquet index per collection, and a footprint map. Two collections: [l2a](./l2a/collection.json) (surface reflectance) and [l1b](./l1b/collection.json) (top-of-atmosphere radiance). Read [AGENTS.md](./AGENTS.md) before you query it.

Browse it in the [data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/wyvern-open-data/catalog.json). The public root is `https://data.source.coop/portolan-mirrors/wyvern-open-data/catalog.json`, and the human-readable page is <https://source.coop/portolan-mirrors/wyvern-open-data>.

## Collections

| Collection | Title | Scenes | Captured |
|---|---|---|---|
| [l2a](./l2a/README.md) | Wyvern L2A surface reflectance scenes | 157 | 2024-05-06 to 2026-10-29 |
| [l1b](./l1b/README.md) | Wyvern L1B top-of-atmosphere radiance scenes | 6 | 2025-01-24 to 2025-12-15 |

163 items in all. Read each collection's README for its bands, files and limitations, and [AGENTS.md](./AGENTS.md) before you query.

## Who should use it

Researchers, students and analysts who want to try spaceborne hyperspectral imagery without a purchase or a sign-up. Wyvern's [program post](https://www.wyvern.space/blog/wyvern-launches-open-data-program-to-provide-unrestricted-hyperspectral-data-access) says the program aims "to help accelerate testing and adoption of data for transformative applications across industry, government, and academia". The scenes suit method development: spectral indices, unmixing, classification of crops, minerals or water, and comparison with multispectral sensors. Wyvern labels each L2A scene with the applications it suits (Agriculture, Coastal, Mining, Forestry, Disaster and others; see the l2a README).

They do not suit monitoring a place over time or mapping a region wall to wall: the archive is 163 scenes chosen by Wyvern, not a systematic acquisition. The imagery is not orthorectified, so it is not fit for survey-grade positioning.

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

A mirror of Wyvern's STAC catalog at <https://wyvern-odp.com/catalog.json>, maintained in git at <https://github.com/portolan-mirrors/wyvern-open-data>. The imagery stays on Wyvern's servers. This catalog publishes the STAC, an item index per collection, footprint tiles, styles and thumbnails. The repository README says how to rebuild and publish it.

Contact: nissim@radiant.earth, or open an issue at <https://github.com/portolan-mirrors/wyvern-open-data/issues>.
Last sync: 2026-12-24T17:10:51Z.

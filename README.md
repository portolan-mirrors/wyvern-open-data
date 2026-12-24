# Wyvern Open Data Program: Portolan catalog

The git-backed [Portolan](https://www.portolan-sdi.org/) catalog that mirrors
the [Wyvern Open Data Program](https://www.wyvern.space/blog/wyvern-launches-open-data-program-to-provide-unrestricted-hyperspectral-data-access):
free hyperspectral scenes from Wyvern's Dragonette satellites under CC BY 4.0.

- Published catalog: <https://data.source.coop/portolan-mirrors/wyvern-open-data/catalog.json>
- Human-readable page: <https://source.coop/portolan-mirrors/wyvern-open-data>
- Data browser: <https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/wyvern-open-data/catalog.json>
- Upstream STAC: <https://wyvern-odp.com/catalog.json>
- Request: [portolan-data#168](https://github.com/portolan-sdi/portolan-data/issues/168)

The imagery is linked in place on Wyvern's servers and never copied. The
bucket holds STAC 1.1 item JSON, a stac-geoparquet `items.parquet` per
collection, scene footprints as PMTiles, styles, thumbnails and docs.

## Layout

| Path | What it is |
|---|---|
| `catalog/` | The published tree. Tracked: catalog and collection JSON, `AGENTS.md`, styles, thumbnails, logo. Generated and ignored: item JSON, `items.parquet`, `footprints.pmtiles`, `versions/` |
| `tools/wyvern.py` | Reads Wyvern's STAC and turns an upstream item into a mirror item |
| `tools/build.py` | Writes the items, the item links, extents and summaries, `items.parquet` and `footprints.pmtiles` |
| `tools/styles.py` | Writes the MapLibre styles |
| `tools/thumbnail.sh` | Renders the thumbnails with chiitiler and the portolan-thumbnails skill |
| `tools/build_docs.py` | Writes every `README.md` under `catalog/` from the STAC |
| `tools/measure_sizes.py` | Measures upstream asset sizes with HEAD requests |
| `tools/publish.py` | Syncs `catalog/` to the bucket. Dry run by default |
| `tests/` | The gates. `python3 tests/run_all.py` runs them all |

## Rebuild

Use a Python with stac-geoparquet, shapely and duckdb (the portolan-cli tool
environment has them), and tippecanoe on `PATH`:

```bash
PY=~/.local/share/uv/tools/portolan-cli/bin/python
$PY tools/build.py --refresh     # follow upstream, rewrite item links and extents
python3 tools/styles.py
CHIITILER=/path/to/chiitiler SKILL=/path/to/portolan-thumbnails bash tools/thumbnail.sh
$PY tools/build.py               # restamp file:size and file:checksum
python3 tools/build_docs.py
$PY tests/run_all.py
```

Without `--refresh`, `tools/build.py` writes items only for the ids the
tracked `collection.json` lists, so a build never changes because Wyvern added
a scene. CI runs `tools/build.py --no-data` before the gates, because item
JSON is not in git.

## Publishing

Publishing is by script. A maintainer publishes each change after it merges
to `main`.

From CI, `tools/publish.py --confirm` writes the real bucket
(`write_prefix` in `catalog.publish.yaml`) with the org-wide OIDC role
`arn:aws:iam::939788573396:role/source-coop-portolan-mirrors`. No repository
secret is involved.

From a maintainer's machine, use source-coop CLI credentials through the
gateway:

```bash
eval "$(source-coop creds --format env)"
env -u AWS_PROFILE \
  PUBLISH_WRITE_PREFIX=s3://portolan-mirrors/wyvern-open-data \
  PUBLISH_ENDPOINT_URL=https://data.source.coop \
  ~/.local/share/uv/tools/portolan-cli/bin/python tools/publish.py --confirm
```

`tools/publish.py` uploads only files whose bytes changed and never deletes.
It and `portolan push` do not interoperate. This repository uses only
`tools/publish.py`.

## Upstream gaps

- Wyvern's items say `license: proprietary`. Their licence PDF grants CC BY 4.0.
- `wyvern-data.com` ignores `Range` on the large COGs when the request carries
  an `Origin` header, so browsers cannot read them partially.
- `wyvern-data.com` rate-limits bursts with HTTP 429.
- Two item assets write `roles` as a string, not a list.

## License

The code in this repository is under the [LICENSE](LICENSE) file. The data and
metadata from Wyvern are CC BY 4.0, © Wyvern Incorporated.

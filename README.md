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
collection, scene footprints as GeoParquet and PMTiles, styles, thumbnails and
docs.

## Layout

| Path | What it is |
|---|---|
| `catalog/` | The published tree. Tracked: catalog and collection JSON, `AGENTS.md`, styles, thumbnails, logo. Generated and ignored: item JSON, `items.parquet`, `footprints.parquet`, `footprints.pmtiles`, `versions/` |
| `tools/wyvern.py` | Reads Wyvern's STAC and turns an upstream item into a mirror item |
| `tools/build.py` | Writes the items, the item links, extents and summaries, `items.parquet`, `footprints.parquet` and `footprints.pmtiles` |
| `tools/styles.py` | Writes the MapLibre styles |
| `tools/thumbnail.sh` | Renders the thumbnails with chiitiler and the portolan-thumbnails skill |
| `tools/build_docs.py` | Writes every `README.md` under `catalog/` from the STAC |
| `tools/sync.py` | Finds new or changed upstream scenes and rebuilds only those collections |
| `tools/measure_sizes.py` | Measures upstream asset sizes with HEAD requests |
| `tools/publish.py` | Syncs `catalog/` to the bucket. Dry run by default |
| `state/upstream.json` | Fingerprint of every upstream item at the last sync |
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
$PY tools/sync.py --record       # record the fingerprints of what build.py built
$PY tests/run_all.py
```

Without `--refresh`, `tools/build.py` writes items only for the ids the
tracked `collection.json` lists, so a build never changes because Wyvern added
a scene. CI runs `tools/build.py --no-data` before the gates, because item
JSON is not in git.

## Publishing

Publishing is by script. The scheduled sync publishes from CI. A maintainer
publishes a hand-made change after it merges to `main`.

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

## How this mirror stays current

[`.github/workflows/sync.yml`](.github/workflows/sync.yml) runs every day at
06:23 UTC. Wyvern adds scenes to the program with no stated cadence, so a
daily probe catches a release within a day.

1. **Probe.** `tools/sync.py --dry-run` crawls Wyvern's STAC: the
   collections, then each item JSON once, about 190 small requests to
   wyvern-odp.com and none to the imagery host. It fingerprints every item
   (its JSON without links, plus the Wyvern groupings it is filed under) and
   compares the result with `state/upstream.json`. When nothing changed, the
   run stops and publishes nothing.
2. **Rebuild.** From that one saved crawl, `tools/sync.py` fetches each
   published `items.parquet` (checking its `file:checksum`), runs
   `tools/build.py --refresh <changed collections>`, archives every outgoing
   index whose bytes changed as `versions/<UTC date>.parquet`, checks that
   every year, satellite and spectral range has a colour in the styles,
   renders the thumbnails and regenerates the READMEs. Both indexes are
   rebuilt, because a new capture adds a related link to its other level.
3. **Gate and publish.** The gates in `tests/run_all.py` run, documented
   queries included. The job assumes the OIDC role, uploads the archived
   versions, then the rest with `tools/publish.py --confirm`, and runs every
   documented query against the bucket. Only `main` publishes.
4. **Commit.** Once the publish step succeeded, a separate job with no cloud
   credentials commits the changed tracked files (collection JSON, READMEs,
   thumbnails, `state/upstream.json`) to `main`. The new fingerprints reach
   git only then, so a run that fails before publishing is retried the next
   day.
5. **Report.** A failed run opens one "Scheduled sync failed" issue, or
   comments on the open one.

Run it by hand from the Actions tab: `dry_run` prints what changed, and
`force` rebuilds named collections whether or not they changed.

A weekly [docs check](.github/workflows/docs-check.yml) runs every SQL block
in the published docs against the bucket and compares the published STAC and
docs with `main`.

A scene that Wyvern stops serving is never dropped automatically: the build
fails and the issue opens, because a missing scene can be an outage. After
checking that the withdrawal is real, a maintainer runs the same sync, with
the publishing environment above and the thumbnail renderer (a chiitiler
checkout and the portolan-thumbnails skill, as in `sync.yml`):

```bash
eval "$(source-coop creds --format env)"
env -u AWS_PROFILE \
  PUBLISH_WRITE_PREFIX=s3://portolan-mirrors/wyvern-open-data \
  PUBLISH_ENDPOINT_URL=https://data.source.coop \
  CHIITILER=~/chiitiler SKILL=~/portolan-skills/skills/portolan-thumbnails \
  ~/.local/share/uv/tools/portolan-cli/bin/python tools/sync.py --allow-removal --publish
```

Every step it runs (build, gates, publish) inherits that environment and
interpreter.

`--publish` refuses to start without the renderer. It archives the outgoing index, rebuilds, checks the styles, renders
the thumbnails, regenerates the READMEs, runs the gates, publishes the archive
and then the rest, and records the new state last.

A new year of captures needs a colour in `tools/styles.py` before it can
publish: the style check stops the sync and opens the issue instead of
publishing a legend that lies. GitHub disables a schedule after 60 days with
no repository activity, so a quiet upstream can let the sync lapse. Re-enable
it from the Actions tab.

## Upstream gaps

- Wyvern's items say `license: proprietary`. Their licence PDF grants CC BY 4.0.
- `wyvern-data.com` ignores `Range` on the large COGs when the request carries
  an `Origin` header, so browsers cannot read them partially.
- `wyvern-data.com` rate-limits bursts with HTTP 429.
- Two item assets write `roles` as a string, not a list.

## License

The code in this repository is under the [LICENSE](LICENSE) file. The data and
metadata from Wyvern are CC BY 4.0, © Wyvern Incorporated.

# AGENTS.md: wyvern-open-data repository

The git-backed Portolan catalog that mirrors Wyvern's Open Data Program STAC
(<https://wyvern-odp.com/catalog.json>) to
`https://data.source.coop/portolan-mirrors/wyvern-open-data/`. Read
[README.md](README.md) first: it has the layout, the rebuild, publishing and
the sync.

Use conventional commits. Every commit passes `roborev review <sha> --wait`
before it is pushed.

## The publish boundary

`catalog/` is the published catalog. Everything in it is published by
`tools/publish.py`, including the files `tools/build.py` generates there and
git ignores (item JSON, `items.parquet`, `footprints.parquet`, `footprints.pmtiles`,
`versions/`).
Nothing outside it is ever published. Do not add a path outside `publish_dir`
to `tools/publish.py`.

## Generated files: edit the generator

- Item JSON, item links, extents, summaries and `updated`: `tools/build.py`
  and `tools/wyvern.py`.
- `catalog/**/README.md`: `tools/build_docs.py`. Never hand-edit a README.
- Styles: `tools/styles.py`.
- Thumbnails: `tools/thumbnail.sh`.
- `state/upstream.json`: `tools/sync.py`.

`catalog/**/AGENTS.md` and the hand-written parts of each `collection.json`
(title, description, providers, links other than `item`, assets,
`item_assets`) are edited directly.

## Imagery is linked, never copied

Every `data`, mask and preview href points at Wyvern's servers. Do not copy
the COGs into the bucket. Never commit a GeoParquet, COG or PMTiles file.

## Published agent guides

Every claim in a `catalog/**/AGENTS.md` is quoted from a source or measured
from the data, and every query in one was run against the published files.
`tests/test_queries.py` runs each SQL block locally; the weekly docs check
runs them against the bucket.

## The conformance allow-list

`ACCEPTED` in `tests/test_conformance.py` is empty. Never add an entry without
a matching row in `docs/conformance.md` giving the rule, where it fires, why it
is accepted, and the issue tracking its removal.

## Upstream etiquette

`wyvern-data.com` rate-limits bursts with HTTP 429 and `Retry-After: 120`.
Keep requests to it serial and slow; `tools/measure_sizes.py` shows the
pattern. The build and the sync read only `wyvern-odp.com`.

## The links back to this repository

`catalog/catalog.json` carries absolute `vcs` and `issues` links to
<https://github.com/portolan-mirrors/wyvern-open-data>. Keep them absolute.

# Portolan Conformance

Conformance means passing [rashid](https://github.com/portolan-sdi/rashid),
not claiming to conform, so it runs in CI:

```bash
python3 tests/test_conformance.py
```

That gate fails on any error-severity finding whose rule is not listed below.
The list starts empty and it must never grow without a row here. A known
deviation with an issue number is a debt someone can pay off. A silently
widened allow-list is a false claim about what this catalog conforms to.

## The rashid version floor

The gate needs rashid `>=0.5.2,<0.6.0`. It reads `rashid --version` and fails
outside that range. It also fails when rashid is absent, and prints the install
command. A skip would report a green run for a catalog that no validator read.

The floor is 0.5.2, reviewed with its bundled Portolan v0.3.0 rules.
The CI install step uses the same range as the gate.

The upper bound stops an unreviewed 0.6 rule set from changing what this gate
means. Review the new rules before you raise the bounds.

`tests/test_stac_valid.py` checks STAC schemas and declared extensions with
`stac-node-validator`. Both validator gates fail when their tool is absent.

## Accepted deviations

No error is accepted. `ACCEPTED` in `tests/test_conformance.py` is empty.

## Warnings left open

rashid 0.5.2 reports three warnings. None blocks the gate. Each is a choice,
recorded here so the next maintainer can revisit it.

| Rule | Where | Why it stays | What would clear it |
|---|---|---|---|
| PTL-VIZ-007 | `l2a`, `l1b` | An overview COG of the mosaic needs pixels from every scene. The mirror copies no imagery, and `wyvern-data.com` allows about one request a minute after a burst, so reading even the coarsest overview of 163 COGs takes hours per sync. The scenes are 20 km strips scattered over the world, so a global 8-bit mosaic would be almost all nodata. The footprint PMTiles and the thumbnails carry the overview instead. | A Wyvern-hosted mosaic or georeferenced previews upstream |
| PTL-CAT-001 | `l2a` | The 157 children are items of one dataset, not child catalogs. Splitting them into per-year collections, as Wyvern's own STAC does, would split one `items.parquet` into three and make the cross-year query the catalog exists for harder. Year, satellite and spectral range are columns in `items.parquet` and colours in the styles. | A Portolan way to group items inside one collection |
| PTL-EXT-002 (info) | items | The eo v2.0.0, processing v1.2.0, sat v1.0.0 and view v1.0.0 schemas are not pinned by rashid's extension registry. `tests/test_stac_valid.py` validates them with stac-node-validator. | Registry pins in a later rashid |

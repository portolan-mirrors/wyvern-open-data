#!/usr/bin/env python3
"""Cheap guards on the generated items. Run tools/build.py first.

- every item link in a collection resolves to an item of that collection
- every item says license CC-BY-4.0 (never "proprietary") and links the PDF
- every data asset lists its bands with centre wavelength and FWHM
- every item's band count is 23 or 31, the two Dragonette band sets
- no item directory exists that its collection does not list

Run: python3 tests/test_items.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "catalog"
errors: list[str] = []
count = 0

for cid in ("l2a", "l1b"):
    cdir = CATALOG / cid
    collection = json.loads((cdir / "collection.json").read_text())
    if collection.get("license") != "CC-BY-4.0":
        errors.append(f"{cid}: collection license is {collection.get('license')!r}")
    listed = set()
    for link in collection["links"]:
        if link["rel"] != "item":
            continue
        path = (cdir / link["href"]).resolve()
        listed.add(path.parent.name)
        if not path.exists():
            errors.append(f"{cid}: {link['href']} missing; run tools/build.py")
            continue
        item = json.loads(path.read_text())
        count += 1
        where = f"{cid}/{item['id']}"
        if item["id"] != path.parent.name:
            errors.append(f"{where}: id does not match its directory")
        if item.get("collection") != cid:
            errors.append(f"{where}: collection is {item.get('collection')!r}")
        if item["properties"].get("license") != "CC-BY-4.0":
            errors.append(f"{where}: license is {item['properties'].get('license')!r}")
        if "proprietary" in json.dumps(item).lower():
            errors.append(f"{where}: the word 'proprietary' appears in the item")
        if not any(l["rel"] == "license" and l["href"].endswith(".pdf") for l in item["links"]):
            errors.append(f"{where}: no license link to the EULA PDF")
        bands = item["assets"]["data"].get("bands", [])
        if len(bands) not in (23, 31):
            errors.append(f"{where}: data asset has {len(bands)} bands")
        for band in bands:
            if not {"eo:center_wavelength", "eo:full_width_half_max"} <= band.keys():
                errors.append(f"{where}: band {band.get('name')} lacks wavelength fields")
                break
    for child in cdir.iterdir():
        if child.is_dir() and child.name.startswith("wyvern_") and child.name not in listed:
            errors.append(f"{cid}: {child.name}/ is not listed in collection.json")

if errors:
    print("\n".join(f"error  {e}" for e in errors[:50]))
    raise SystemExit(1)
print(f"OK: {count} items, all CC-BY-4.0, all with band wavelengths")

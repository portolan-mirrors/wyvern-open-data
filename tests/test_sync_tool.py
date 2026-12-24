#!/usr/bin/env python3
"""Offline checks of tools/sync.py: change detection, archiving, state guard.

No network: synthetic upstream snapshots and a temporary catalog stand in for
Wyvern's STAC and the bucket.
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import sync  # noqa: E402

sync.PYTHON = sys.executable

failures: list[str] = []


def check(ok: bool, what: str) -> None:
    if not ok:
        failures.append(what)


def item(item_id: str, level: str, cloud: float = 1.0) -> dict:
    return {
        "id": item_id,
        "properties": {"processing:level": level, "eo:cloud_cover": cloud},
        "links": [{"rel": "self", "href": f"https://example.test/{item_id}.json"}],
    }


def upstream(items: list[dict], membership: dict | None = None) -> dict:
    return {
        "items": {i["id"]: (f"https://example.test/{i['id']}.json", i) for i in items},
        "membership": membership or {},
    }


a, b, c = item("a_l2a", "L2A"), item("b_l2a", "L2A"), item("c_l1b", "L1B")
base = sync.current_state(upstream([a, b, c]))
check(set(base) == {"l2a", "l1b"}, "state has one entry per collection")
check(set(base["l2a"]) == {"a_l2a", "b_l2a"} and set(base["l1b"]) == {"c_l1b"},
      "items go to the collection of their processing level")

# Unchanged upstream: nothing is due.
check(sync.diff(base, sync.current_state(upstream([a, b, c]))) == {},
      "an unchanged upstream yields no change")

# Links alone do not count as a change.
relinked = json.loads(json.dumps(a))
relinked["links"].append({"rel": "via", "href": "https://example.test/x"})
check(sync.diff(base, sync.current_state(upstream([relinked, b, c]))) == {},
      "a links-only edit is not a change")

# A grouping change (Wyvern's application collections) is a change.
regrouped = sync.current_state(upstream([a, b, c], {"a_l2a": [("application", "Mining")]}))
check(sync.diff(base, regrouped) == {"l2a": {"added": [], "removed": [], "changed": ["a_l2a"]}},
      "a membership-only change marks the item changed")

# A grouping outside the keyword groups is not.
other = sync.current_state(upstream([a, b, c], {"a_l2a": [("year", "2025")]}))
check(sync.diff(base, other) == {}, "year membership is not a keyword change")

# Additions, removals and property edits, per collection.
edited = item("b_l2a", "L2A", cloud=9.0)
d = item("d_l1b", "L1B")
change = sync.diff(base, sync.current_state(upstream([edited, c, d])))
check(change == {
    "l2a": {"added": [], "removed": ["a_l2a"], "changed": ["b_l2a"]},
    "l1b": {"added": ["d_l1b"], "removed": [], "changed": []},
}, f"additions, removals and edits are reported per collection, got {change}")

# The state guard and archiving work on a temporary catalog.
with tempfile.TemporaryDirectory() as tmp:
    catalog = Path(tmp) / "catalog"
    sync.CATALOG = catalog
    sync.ROOT = Path(tmp)
    sync.STATE = Path(tmp) / "state" / "upstream.json"
    for cid, ids in (("l2a", ["a_l2a", "b_l2a"]), ("l1b", ["c_l1b"])):
        (catalog / cid).mkdir(parents=True)
        (catalog / cid / "items.parquet").write_bytes(b"new index " + cid.encode())
        collection = {
            "assets": {"items": {"href": "./items.parquet",
                                 "file:checksum": sync.multihash(catalog / cid / "items.parquet")}},
            "links": [{"rel": "item", "href": f"./{i}/{i}.json"} for i in ids],
        }
        (catalog / cid / "collection.json").write_text(json.dumps(collection))

    check(sync.unbuilt(base) == [], "a catalog holding the state's items passes the guard")
    sync.write_state(base)
    check(sync.STATE.exists(), "a built state is recorded")

    ahead = sync.current_state(upstream([a, b, c, d]))
    check(len(sync.unbuilt(ahead)) == 1, "an unbuilt upstream addition is caught")
    sync.STATE.unlink()
    try:
        sync.write_state(ahead)
        check(False, "write_state refuses a state the catalog does not hold")
    except SystemExit:
        pass
    check(not sync.STATE.exists(), "a refused state is not written")

    # An outgoing index equal to the new one is not archived.
    same = Path(tmp) / "same.parquet"
    same.write_bytes(b"new index l2a")
    sync.archive_index("l2a", "2027-01-01", same)
    collection = json.loads((catalog / "l2a" / "collection.json").read_text())
    check("version-2027-01-01" not in collection["assets"], "an unchanged index is not archived")

    # A different outgoing index is archived with its own checksum.
    old = Path(tmp) / "old.parquet"
    old.write_bytes(b"old index l2a")
    sync.archive_index("l2a", "2027-01-01", old)
    collection = json.loads((catalog / "l2a" / "collection.json").read_text())
    version = collection["assets"].get("version-2027-01-01", {})
    check(version.get("roles") == ["archive"], "the archived index has the archive role")
    check(version.get("file:checksum") == sync.multihash(old), "the archive keeps the old checksum")
    check((catalog / "l2a" / "versions" / "2027-01-01.parquet").read_bytes() == b"old index l2a",
          "the archive holds the outgoing bytes")

    # A second sync on the same day keeps the first archive.
    newer = Path(tmp) / "newer.parquet"
    newer.write_bytes(b"another index")
    sync.archive_index("l2a", "2027-01-01", newer)
    check((catalog / "l2a" / "versions" / "2027-01-01.parquet").read_bytes() == b"old index l2a",
          "an archived version is never overwritten")
    collection = json.loads((catalog / "l2a" / "collection.json").read_text())
    second = collection["assets"].get("version-2027-01-01-2", {})
    check(second.get("file:checksum") == sync.multihash(newer),
          "a second outgoing index on one day gets its own numbered archive")

    # The same outgoing index is not archived twice.
    sync.archive_index("l2a", "2027-01-02", old)
    collection = json.loads((catalog / "l2a" / "collection.json").read_text())
    check("version-2027-01-02" not in collection["assets"], "an archived index is not archived again")

    # State goes to the destination asked for, and nowhere else.
    side = Path(tmp) / "side.json"
    before = sync.STATE.read_text() if sync.STATE.exists() else None
    sync.write_state(base, side)
    check(side.exists(), "the state goes to the requested path")
    check((sync.STATE.read_text() if sync.STATE.exists() else None) == before,
          "a side state leaves state/upstream.json alone")

if failures:
    print("\n".join(f"FAIL: {f}" for f in failures))
    sys.exit(1)
print("OK: sync change detection, archiving and the state guard hold")

#!/usr/bin/env python3
"""Find what changed in Wyvern's STAC since the last sync, and rebuild only that.

    python3 tools/sync.py --dry-run      # print what changed and stop
    python3 tools/sync.py                # rebuild the changed collections
    python3 tools/sync.py --publish      # ... then run the gates and publish
    python3 tools/sync.py --force l2a    # rebuild l2a even if nothing changed
    python3 tools/sync.py --record       # after a manual tools/build.py --refresh:
                                         # store the fingerprints of what it built

The scheduled workflow .github/workflows/sync.yml runs this daily. No agent
takes part.

Change detection is one crawl of Wyvern's STAC: the year/, l1b/,
application/ and product-type/ collections, then each item JSON once (about
190 small requests to wyvern-odp.com, none to the imagery host). Each item's
fingerprint is a SHA-256 of its upstream JSON without links, plus the Wyvern
groupings it sits in. ``state/upstream.json``, tracked in git, holds the
fingerprints of the last sync. A collection is changed when an item was
added, removed, or has a new fingerprint. When nothing changed, the run
writes nothing and publishes nothing.

Every step reads one crawl, saved as a snapshot, so the fingerprints, the
build, the style check and the recorded state all describe the same upstream.
When something changed the run:

1. fetches each collection's published items.parquet and checks it against
   the ``file:checksum`` in collection.json (a mismatch means something
   outside this repository wrote to the bucket, and the run stops);
2. runs ``tools/build.py --refresh <changed> --snapshot``. Both indexes are
   rebuilt, because a new capture can add a related link to the other level;
3. archives each outgoing index whose bytes changed as
   ``<collection>/versions/<UTC date>.parquet``, a ``version-<date>`` asset
   with the ``archive`` role. A version object is never overwritten;
4. checks that every value the styles colour (year, satellite, spectral
   range) is a branch of each style's expression, so no legend lies;
5. re-renders the thumbnails when CHIITILER and SKILL are set, restamps
   them, and regenerates the READMEs;
6. checks that every collection.json lists exactly the snapshot's items,
   then writes the new fingerprints to ``state/upstream.json``.

With --publish (a maintainer's run) the state is written only after the gates
pass, the archives upload, and the rest uploads. The workflow does the same in
separate steps and commits the tracked files in a credential-free job.

A scene Wyvern stops serving fails the build. After checking it is a real
withdrawal, run ``tools/sync.py --allow-removal --publish``.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import wyvern  # noqa: E402
import build  # noqa: E402
from build import COLLECTIONS, multihash  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "catalog"
STATE = ROOT / "state" / "upstream.json"
PENDING = ROOT / ".build" / "published"
PUBLIC = "https://data.source.coop/portolan-mirrors/wyvern-open-data"
PYTHON = sys.executable


def current_state(upstream: dict) -> dict[str, dict[str, str]]:
    level_to_coll = {level: cid for cid, level in COLLECTIONS.items()}
    state: dict[str, dict[str, str]] = {cid: {} for cid in COLLECTIONS}
    for item_id, (_url, doc) in sorted(upstream["items"].items()):
        cid = level_to_coll[doc["properties"]["processing:level"]]
        state[cid][item_id] = build.fingerprint(doc, upstream["membership"].get(item_id, []))
    return state


def diff(old: dict, new: dict) -> dict[str, dict[str, list[str]]]:
    out = {}
    for cid in COLLECTIONS:
        before, after = old.get(cid, {}), new.get(cid, {})
        change = {
            "added": sorted(set(after) - set(before)),
            "removed": sorted(set(before) - set(after)),
            "changed": sorted(i for i in set(after) & set(before) if after[i] != before[i]),
        }
        if any(change.values()):
            out[cid] = change
    return out


def run(*args: str) -> None:
    print("+ " + " ".join(args), flush=True)
    subprocess.run(args, cwd=ROOT, check=True)


def committed_checksum(cid: str) -> str | None:
    """items file:checksum in collection.json as committed at HEAD."""
    shown = subprocess.run(
        ["git", "show", f"HEAD:catalog/{cid}/collection.json"],
        cwd=ROOT, capture_output=True, text=True,
    )
    if shown.returncode != 0:
        return None
    return json.loads(shown.stdout)["assets"].get("items", {}).get("file:checksum")


def working_checksum(cid: str) -> str | None:
    collection = json.loads((CATALOG / cid / "collection.json").read_text())
    return collection["assets"].get("items", {}).get("file:checksum")


def fetch_published_index(cid: str, dest: Path) -> bool:
    """Download the published items.parquet, verified. False if none is published."""
    pending = PENDING / f"{cid}.sha"
    expected = {c for c in (committed_checksum(cid), working_checksum(cid),
                            pending.read_text().strip() if pending.exists() else None) if c}
    try:
        with urllib.request.urlopen(f"{PUBLIC}/{cid}/items.parquet", timeout=120) as response:
            dest.write_bytes(response.read())
    except urllib.error.HTTPError as exc:
        if exc.code != 404:
            raise
        print(f"note   {cid}: no items.parquet is published yet; nothing to archive")
        return False
    # The bucket holds either what main records, or (after a maintainer's
    # publish that is not committed yet) what this checkout records.
    if expected and multihash(dest) not in expected:
        sys.exit(
            f"error  {cid}: the published items.parquet does not match collection.json's "
            "file:checksum. Something outside this repository wrote to the bucket; stop."
        )
    # Remember the verified published index until a publish replaces it, so
    # a failed rebuild that rewrote collection.json can be rerun.
    PENDING.mkdir(parents=True, exist_ok=True)
    pending.write_text(multihash(dest) + "\n")
    return True


def archive_index(cid: str, label: str, outgoing: Path) -> None:
    """Keep the outgoing index as an archived version, if the new one differs."""
    path = CATALOG / cid / "collection.json"
    collection = json.loads(path.read_text())
    old = multihash(outgoing)
    if collection["assets"]["items"].get("file:checksum") == old:
        print(f"same   {cid}: index unchanged; nothing to archive")
        return
    # One archive per outgoing index: a second sync on the same day archives
    # under a numbered key, and an index already archived is not archived twice.
    for asset in collection["assets"].values():
        if "archive" in asset.get("roles", []) and asset.get("file:checksum") == old:
            print(f"note   {cid}: this index is already archived as {asset['href']}")
            return
    name, n = label, 1
    while f"version-{name}" in collection["assets"]:
        n += 1
        name = f"{label}-{n}"
    key = f"version-{name}"
    target = CATALOG / cid / "versions" / f"{name}.parquet"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(outgoing.read_bytes())
    collection["assets"][key] = {
        "href": f"./versions/{name}.parquet",
        "type": "application/vnd.apache.parquet",
        "roles": ["archive"],
        "title": f"Item index as published before the {label} sync",
        "description": "The items.parquet this collection published before the sync of this date. Never rewritten.",
        "file:size": target.stat().st_size,
        "file:checksum": old,
    }
    path.write_text(json.dumps(collection, indent=2, ensure_ascii=False) + "\n")
    print(f"ok     {cid}: archived the previous index as {target.relative_to(ROOT)}")


def unbuilt(state: dict[str, dict[str, str]]) -> list[str]:
    """Collections whose collection.json does not list exactly the state's items."""
    problems = []
    for cid in COLLECTIONS:
        collection = json.loads((CATALOG / cid / "collection.json").read_text())
        listed = {Path(l["href"]).stem for l in collection["links"] if l["rel"] == "item"}
        want = set(state.get(cid, {}))
        if listed != want:
            problems.append(f"{cid}: collection.json lists {len(listed)} items, upstream "
                            f"{len(want)}; differ: {sorted(listed ^ want)[:5]}")
    return problems


def write_state(state: dict, dest: Path | None = None) -> None:
    """The one place state is written: only a state the catalog holds."""
    dest = dest or STATE
    problems = unbuilt(state)
    if problems:
        sys.exit("error  refusing to record a state the catalog does not hold:\n  "
                 + "\n  ".join(problems))
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(state, indent=1, sort_keys=True) + "\n")
    print(f"ok     wrote {sum(len(v) for v in state.values())} fingerprints to {dest}")


def check_styles(cid: str) -> list[str]:
    """Every value a style colours must be a branch of its match expression."""
    import duckdb

    columns = {"year": "year(datetime AT TIME ZONE 'UTC')", "platform": "platform",
               "spectral_range": "CASE WHEN len(assets.data.bands) = 31 "
                                 "THEN 'Extended VNIR' ELSE 'Standard VNIR' END"}
    parquet = (CATALOG / cid / "items.parquet").as_posix()
    problems = []
    for style_path in sorted((CATALOG / cid / "styles").glob("*.json")):
        style = json.loads(style_path.read_text())
        layer = next(l for l in style["layers"] if l["type"] == "fill")
        expr = layer["paint"]["fill-color"]
        if expr[0] != "match":
            continue
        field = expr[1][1]
        branches = set(expr[2:-1:2])
        values = {row[0] for row in duckdb.sql(
            f"SELECT DISTINCT {columns[field]} FROM read_parquet('{parquet}')").fetchall()}
        missing = values - branches
        unused = branches - values
        if missing:
            problems.append(f"{cid}/{style_path.name}: values with no colour: {sorted(missing)}")
        if unused:
            problems.append(f"{cid}/{style_path.name}: legend entries with no scenes: {sorted(unused)}")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--publish", action="store_true")
    mode.add_argument("--record", action="store_true",
                      help="record the fingerprints of the last tools/build.py run")
    parser.add_argument("--force", nargs="*", metavar="COLLECTION", default=None)
    parser.add_argument("--allow-removal", action="store_true",
                        help="drop scenes upstream stopped serving (check first)")
    parser.add_argument("--state-out", metavar="PATH",
                        help="write the new state here instead of state/upstream.json "
                             "(the workflow's commit job moves it into place)")
    args = parser.parse_args()
    if args.state_out and (args.publish or args.record or args.dry_run):
        parser.error("--state-out only goes with a plain rebuild run")
    if args.publish and not (os.environ.get("CHIITILER") and os.environ.get("SKILL")):
        parser.error("--publish needs CHIITILER and SKILL, so the thumbnails follow the scenes")

    if args.record:
        # The state of what the last build wrote, not of upstream now.
        built = build.read_built_state()
        if set(built) != set(COLLECTIONS):
            sys.exit("error  run tools/build.py first; it records what it built, and "
                     "the record is void once collection.json changes")
        write_state(built)
        return 0

    upstream = wyvern.crawl()
    new_state = current_state(upstream)
    old_state = json.loads(STATE.read_text()) if STATE.exists() else {}
    changes = diff(old_state, new_state)
    if args.force is not None:
        for cid in args.force or COLLECTIONS:
            changes.setdefault(cid, {"added": [], "removed": [], "changed": []})

    for cid in COLLECTIONS:
        change = changes.get(cid)
        if change is None:
            print(f"same   {cid}: {len(new_state[cid])} items, nothing changed")
        else:
            print(f"due    {cid}: {len(change['added'])} added, {len(change['removed'])} removed, "
                  f"{len(change['changed'])} changed: "
                  + ", ".join((change["added"] + change["removed"] + change["changed"])[:5]))

    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a") as handle:
            handle.write(f"changed={'true' if changes else 'false'}\n")
            handle.write(f"collections={' '.join(sorted(changes))}\n")
    if not changes or args.dry_run:
        return 0

    with tempfile.TemporaryDirectory(prefix="wyvern-sync-") as tmp:
        return rebuild(args, upstream, new_state, sorted(changes), Path(tmp))


def rebuild(args, upstream: dict, new_state: dict, due: list[str], work: Path) -> int:
    snapshot = work / "upstream.json"
    wyvern.save_snapshot(upstream, snapshot)
    label = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    outgoing = {}
    for cid in COLLECTIONS:
        dest = work / f"{cid}.parquet"
        if fetch_published_index(cid, dest):
            outgoing[cid] = dest

    command = [PYTHON, "tools/build.py", "--refresh", *due, "--snapshot", str(snapshot)]
    if args.allow_removal:
        command.append("--allow-removal")
    run(*command)
    for cid, path in outgoing.items():
        archive_index(cid, label, path)

    problems = [p for cid in COLLECTIONS for p in check_styles(cid)]
    if problems:
        print("\n".join(f"error  {p}" for p in problems))
        print("Fix tools/styles.py against the new scenes, then rerun. Nothing was published.")
        return 1

    if os.environ.get("CHIITILER") and os.environ.get("SKILL"):
        run("bash", "tools/thumbnail.sh", *due)
        # Restamp file:size and file:checksum on the new thumbnails, from the
        # same snapshot, with no new crawl.
        run(*command)
    else:
        print("note   CHIITILER or SKILL unset: thumbnails keep their previous image")
    run(PYTHON, "tools/build_docs.py")

    if not args.publish:
        write_state(new_state, Path(args.state_out) if args.state_out else None)
        return 0

    # A maintainer's publish: the state advances only once everything is up.
    run(PYTHON, "tests/run_all.py")
    run(PYTHON, "tools/publish.py", "--confirm", "--include", "*/versions/*")
    run(PYTHON, "tools/publish.py", "--confirm")
    for cid in COLLECTIONS:
        (PENDING / f"{cid}.sha").unlink(missing_ok=True)
    write_state(new_state)
    print("+ QUERY_REMOTE=1 tests/test_queries.py", flush=True)
    subprocess.run(
        [PYTHON, "tests/test_queries.py"], cwd=ROOT, check=True,
        env={**os.environ, "QUERY_REMOTE": "1"},
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

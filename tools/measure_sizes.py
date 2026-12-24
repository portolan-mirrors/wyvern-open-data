#!/usr/bin/env python3
"""Measure the upstream byte size of every linked asset with HEAD requests.

The mirror links Wyvern's files in place, so their size is the size of the
data a reader can reach through this catalog. The script sends one HEAD per
asset href found in the generated item JSON, one at a time with a pause, because
wyvern-data.com answers bursts with HTTP 429. It honours Retry-After.

    python3 tools/measure_sizes.py            # writes sizes.csv beside the repo
    python3 tools/measure_sizes.py --out x.csv

The CSV has one row per asset: item id, asset key, href, HTTP status,
Content-Length, and the file:size the item declares. The summary printed at
the end compares the two.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "catalog"
USER_AGENT = "portolan-mirror-size-check"


def head(url: str, pause: float) -> tuple[int, int | None]:
    """HEAD one URL. Retry on 429 after the server's Retry-After."""
    for _attempt in range(8):
        request = urllib.request.Request(
            url, method="HEAD", headers={"User-Agent": USER_AGENT}
        )
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                length = response.headers.get("Content-Length")
                return response.status, int(length) if length else None
        except urllib.error.HTTPError as exc:
            if exc.code != 429:
                return exc.code, None
            # The block lasts Retry-After seconds and any request during it
            # extends the block, so wait it out in silence.
            wait = int(exc.headers.get("Retry-After") or 120) + 10
            print(f"429 on {url}; waiting {wait}s", file=sys.stderr, flush=True)
            time.sleep(wait)
    return 429, None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=ROOT.parent / "sizes.csv")
    parser.add_argument("--pause", type=float, default=20.0)
    parser.add_argument("--only", help="measure only this asset key")
    args = parser.parse_args()

    rows = []
    for path in sorted(CATALOG.glob("*/*/*.json")):
        item = json.loads(path.read_text())
        if item.get("type") != "Feature":
            continue
        for key, asset in sorted(item["assets"].items()):
            rows.append((item["id"], key, asset["href"], asset.get("file:size")))
        for link in item["links"]:
            if link["rel"] == "alternate" and link.get("type") == "application/zip":
                rows.append((item["id"], "archive", link["href"], None))
    # The ZIPs declare no size, so measure them first; then the large COGs.
    order = {"archive": 0, "data": 1}
    rows.sort(key=lambda r: (order.get(r[1], 2), r[0]))
    if not rows:
        sys.exit("no items under catalog/; run tools/build.py first")

    # Measurements survive an interrupted run: earlier results come from the
    # CSV and from the checkpoint a run in progress appends to, and the CSV
    # is replaced only once the new one is complete.
    checkpoint = args.out.with_suffix(args.out.suffix + ".partial")
    # done: measured (200 with a Content-Length, zero included); seen: the
    # latest answer for every href tried, failures included, so the CSV keeps
    # a 404 or an exhausted 429 apart from an asset never tried.
    done: dict[str, dict] = {}
    seen: dict[str, dict] = {}
    for source in (args.out, checkpoint):
        if source.exists():
            with source.open() as handle:
                for row in csv.DictReader(handle):
                    if row["status"]:
                        seen[row["href"]] = row
                    if row["status"] == "200" and row["content_length"] != "":
                        done[row["href"]] = row

    header = ["item", "asset", "href", "status", "content_length", "file_size"]
    fresh = not checkpoint.exists()
    with checkpoint.open("a", newline="") as handle:
        writer = csv.writer(handle)
        if fresh:
            writer.writerow(header)
        for count, (item_id, key, href, declared) in enumerate(rows, 1):
            if href in done or (args.only and key != args.only):
                continue
            status, length = head(href, args.pause)
            writer.writerow([item_id, key, href, status, length, declared])
            handle.flush()
            observed = {"status": str(status), "content_length": "" if length is None else str(length)}
            seen[href] = observed
            if status == 200 and length is not None:
                done[href] = observed
            if count % 50 == 0:
                print(f"{count}/{len(rows)}", file=sys.stderr, flush=True)
            time.sleep(args.pause)

    table = []
    for item_id, key, href, declared in rows:
        prior = done.get(href) or seen.get(href, {})
        table.append({
            "item": item_id, "asset": key, "href": href,
            "status": prior.get("status", ""),
            "content_length": prior.get("content_length", ""),
            "file_size": "" if declared is None else str(declared),
        })
    tmp = args.out.with_suffix(args.out.suffix + ".tmp")
    with tmp.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=header)
        writer.writeheader()
        writer.writerows(table)
    tmp.replace(args.out)
    checkpoint.unlink()

    if args.only:
        table = [r for r in table if r["asset"] == args.only]
    ok = [r for r in table if r["status"] == "200" and r["content_length"] != ""]
    total = sum(int(r["content_length"]) for r in ok)
    mismatch = [
        r for r in ok if r["file_size"] and int(r["file_size"]) != int(r["content_length"])
    ]
    print(f"assets: {len(table)}, measured: {len(ok)}, failed: {len(table) - len(ok)}")
    print(f"total bytes: {total} ({total / 1e9:.1f} GB)")
    print(f"Content-Length differs from file:size: {len(mismatch)}")
    by_key: dict[str, int] = {}
    for r in ok:
        by_key[r["asset"]] = by_key.get(r["asset"], 0) + int(r["content_length"])
    for key, size in sorted(by_key.items()):
        print(f"  {key}: {size / 1e9:.2f} GB")
    return 0 if len(ok) == len(table) else 1


if __name__ == "__main__":
    raise SystemExit(main())

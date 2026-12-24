#!/usr/bin/env python3
"""Every ```sql block in a published README.md or AGENTS.md runs and returns rows.

The blocks read the public URLs under public_base. By default the public
prefix is rewritten to the local catalog/ tree, where tools/build.py writes
items.parquet, so the same text is tested before and after publishing. With
QUERY_REMOTE=1 (the scheduled check) the blocks run against the live bucket
unchanged. Under CI_LIGHT=1 without QUERY_REMOTE the check skips: a CI clone
has no parquet.

Put <!-- no-test --> on the line before a fence that should not run, or
<!-- empty-ok --> before one that may return no rows.

Run: python3 tests/test_queries.py
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from publish import load_config  # noqa: E402

config = load_config()
BASE = ROOT / config["publish_dir"]
PUBLIC = config["public_base"].rstrip("/")
FENCE = re.compile(r"(<!--\s*(no-test|empty-ok)\s*-->\s*\n)?```sql\n(.*?)```", re.S)

remote = os.environ.get("QUERY_REMOTE") == "1"
if os.environ.get("CI_LIGHT") == "1" and not remote:
    print("skip: CI_LIGHT is set and QUERY_REMOTE is not; no parquet to query")
    raise SystemExit(0)

try:
    import duckdb
except ImportError:
    print("error  duckdb is not installed: pip install duckdb")
    raise SystemExit(1)

errors: list[str] = []
ran = 0
for doc in sorted(BASE.rglob("*.md")):
    for match in FENCE.finditer(doc.read_text()):
        marker, sql = match.group(2), match.group(3)
        if marker == "no-test":
            continue
        if not remote:
            sql = sql.replace(PUBLIC, BASE.as_posix())
        con = duckdb.connect()
        try:
            rows = None
            for statement in duckdb.extract_statements(sql):
                rows = con.execute(statement).fetchall()
            ran += 1
            if not rows and marker != "empty-ok":
                errors.append(f"{doc.relative_to(ROOT)}: no rows:\n{sql.strip()[:300]}")
        except duckdb.Error as exc:
            errors.append(f"{doc.relative_to(ROOT)}: failed: {exc}\n{sql.strip()[:300]}")
        finally:
            con.close()

if errors:
    print("\n\n".join(f"error  {e}" for e in errors))
    raise SystemExit(1)
print(f"OK: {ran} documented queries ran and returned rows "
      f"({'live bucket' if remote else 'local catalog'})")

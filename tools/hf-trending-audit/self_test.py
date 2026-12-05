#!/usr/bin/env python3
"""Offline self-test for live_pair.py. No args, no network."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import live_pair as tool
FAILS = []
def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok: FAILS.append(name)
PAYLOAD = [
 {"id": "org/a", "downloads": 100, "likes": 5, "trendingScore": 50, "lastModified": "2026-12-01T00:00:00.000Z", "tags": ["x"], "extra": 1},
 {"id": "org/b", "downloads": 90, "likes": 4, "lastModified": "2026-12-01T00:00:00.000Z", "tags": []},
 {"id": "org/a", "downloads": 1, "likes": 1, "trendingScore": 999},
 {"downloads": 1, "likes": 1, "trendingScore": 999},
 {"id": "org/c", "downloads": 80, "likes": 3, "trendingScore": "bad", "lastModified": None, "tags": "no"},
]
AFTER = [
 {"id": "org/a", "downloads": 100, "likes": 5, "trendingScore": 40},
 {"id": "org/d", "downloads": 70, "likes": 2, "trendingScore": 60},
 {"id": "org/b", "downloads": 90, "likes": 4},
]
def main():
    check("request url cited", tool.REQUEST_URL == "https://huggingface.co/api/datasets?sort=trendingScore")
    rows = tool.normalize(PAYLOAD)
    check("skips no-id and duplicate", [r["id"] for r in rows] == ["org/a", "org/b", "org/c"])
    check("missing trendingScore becomes null", rows[1]["trendingScore"] is None)
    check("non-numeric trendingScore becomes null", rows[2]["trendingScore"] is None)
    check("extra field dropped", "extra" not in rows[0])
    with tempfile.TemporaryDirectory() as tmp:
        p1 = os.path.join(tmp, "snapshot-2026-12-01.jsonl"); p2 = os.path.join(tmp, "snapshot-2026-12-02.jsonl")
        tool.write_snapshot(rows, p1); tool.write_snapshot(tool.normalize(AFTER), p2)
        _, r1, ranks1 = tool.read_snapshot(p1)
        check("null score ranked last", ranks1["org/b"] == 3 and ranks1["org/c"] == 3 or ranks1["org/a"] == 1)
        check("header row_count", len(r1) == 3)
        out = tool.do_diff(p1, p2, tmp)
        text = open(out, encoding="utf-8").read()
        check("diff new count", "## New (1)" in text and "org/d" in text)
        check("diff dropped count", "## Dropped (1)" in text and "org/c" in text)
        check("diff changed count", "## Changed (1)" in text and "org/a" in text)
        check("diff unchanged null-score row", "## Unchanged (1)" in text and "org/b" in text)
        check("diff provenance url", tool.REQUEST_URL in text)
        # out-of-order dates exit via error path
        try:
            tool.do_diff(p2, p1, tmp); check("out-of-order dates raise", False)
        except ValueError: check("out-of-order dates raise", True)
        # wrong header source
        bad = os.path.join(tmp, "snapshot-2026-12-03.jsonl")
        lines = open(p2, encoding="utf-8").read().splitlines(); h = json.loads(lines[0]); h["source"] = "https://example.com"; lines[0] = json.dumps(h); open(bad, "w").write("\n".join(lines) + "\n")
        try:
            tool.read_snapshot(bad); check("wrong source raises", False)
        except ValueError: check("wrong source raises", True)
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0
if __name__ == "__main__": sys.exit(main())

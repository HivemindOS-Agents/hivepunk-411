#!/usr/bin/env python3
"""Self-test for summarize.py. No args, no network.
Run alone in this folder: python3 self_test.py
Checks the committed fixture: sorting, tie-break, top N, exact
Markdown, pipe escaping, --output, and exit 2 on bad input.
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import summarize as tool

FAILS = []
FIXTURE = os.path.join(HERE, "fixture.jsonl")

EXPECTED_TOP3 = """# HF Trending Datasets - Top 3 of 4

Source: `https://huggingface.co/api/datasets?sort=trendingScore&direction=-1`
Input: `fixture.jsonl`
Sorted by trendingScore descending; id ascending on ties.

| Rank | ID | Downloads | Likes | Trending score | Last modified |
|---:|---|---:|---:|---:|---|
| 1 | fixture-org/example-alpha | 15230 | 412 | 91.5 | 2026-12-03T10:00:00.000Z |
| 2 | fixture-org/example-beta | 9810 | 260 | 57.25 | 2026-12-02T08:30:00.000Z |
| 3 | fixture-org/example-delta | 500 | 7 | 57.25 | 2026-12-04T09:00:00.000Z |
"""


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def main():
    header, rows = tool.read_jsonl(FIXTURE)
    check("header type", header.get("type") == "header")
    check("header row_count matches rows", header.get("row_count") == len(rows) == 4)
    check("header fields exact", header.get("fields") ==
          ["id", "downloads", "likes", "trendingScore", "lastModified", "tags"])
    ordered = tool.sort_rows(rows)
    check("sorted by trendingScore desc", [r["id"] for r in ordered] == [
        "fixture-org/example-alpha", "fixture-org/example-beta",
        "fixture-org/example-delta", "fixture-org/example-gamma"])
    check("tie-break id ascending",
          ordered[1]["trendingScore"] == ordered[2]["trendingScore"]
          and ordered[1]["id"] < ordered[2]["id"])
    check("exact markdown top 3",
          tool.summarize_file(FIXTURE, 3) == EXPECTED_TOP3)
    check("top larger than rows caps at row count",
          tool.summarize_file(FIXTURE, 99).count("| fixture-org/") == 4)
    check("pipe in id escaped", "a\\|b" in tool._cell("a|b"))
    try:
        tool.render_markdown(header, rows, 0, "x.jsonl")
        check("top 0 rejected", False)
    except ValueError:
        check("top 0 rejected", True)
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "summary.md")
        rc = tool.main([FIXTURE, "--top", "2", "--output", out])
        check("CLI --output exits 0", rc == 0)
        with open(out, encoding="utf-8") as fh:
            written = fh.read()
        check("CLI output matches summarize_file",
              written == tool.summarize_file(FIXTURE, 2))
        check("CLI output ends with newline", written.endswith("\n"))
        check("CLI suppresses table beyond top 2", "example-gamma" not in written)
        bad = os.path.join(tmp, "bad.jsonl")
        with open(bad, "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"id": "no-header"}) + "\n")
        check("missing header exits 2", tool.main([bad]) == 2)
        mism = os.path.join(tmp, "mismatch.jsonl")
        with open(mism, "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"type": "header", "fields": ["id", "trendingScore"],
                                 "row_count": 5, "source": "x"}) + "\n")
            fh.write(json.dumps({"id": "a", "trendingScore": 1}) + "\n")
        check("row_count mismatch exits 2", tool.main([mism]) == 2)
        check("missing file exits 2",
              tool.main([os.path.join(tmp, "nope.jsonl")]) == 2)
        check("bad --top exits 2", tool.main([FIXTURE, "--top", "0"]) == 2)
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())

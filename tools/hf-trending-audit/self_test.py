#!/usr/bin/env python3
"""Self-test for diff_snapshots.py. No args, no network.
Run alone in this folder: python3 self_test.py
Checks fixtures: ranks, new/dropped/changed/unchanged, exact
Markdown, CLI --output, and exit 2 on bad input.
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import diff_snapshots as tool

FAILS = []
A = os.path.join(HERE, "fixture_a.jsonl")
B = os.path.join(HERE, "fixture_b.jsonl")

EXPECTED = """# HF Trending Datasets - Snapshot Diff

Before: `fixture_a.jsonl` (4 rows)
After: `fixture_b.jsonl` (4 rows)
Ranked by trendingScore descending; id ascending on ties.

## New (1)

| Rank (after) | ID | Trending score |
|---:|---|---:|
| 3 | fixture-org/example-epsilon | 70 |

## Dropped (1)

| Rank (before) | ID | Trending score |
|---:|---|---:|
| 3 | fixture-org/example-delta | 57.25 |

## Changed (3)

| ID | Rank before | Rank after | Rank change | Score before | Score after | Score change |
|---|---:|---:|---:|---:|---:|---:|
| fixture-org/example-beta | 2 | 1 | +1 | 57.25 | 100 | +42.75 |
| fixture-org/example-alpha | 1 | 2 | -1 | 91.5 | 80 | -11.5 |
| fixture-org/example-gamma | 4 | 4 | +0 | 12 | 30 | +18 |

## Unchanged (0)

None.
"""


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def main():
    _, a_rows, a_ranks = tool.read_jsonl(A)
    _, b_rows, b_ranks = tool.read_jsonl(B)
    check("a ranks tie-break id asc", a_ranks == {"fixture-org/example-alpha": 1, "fixture-org/example-beta": 2, "fixture-org/example-delta": 3, "fixture-org/example-gamma": 4})
    check("b ranks", b_ranks == {"fixture-org/example-beta": 1, "fixture-org/example-alpha": 2, "fixture-org/example-epsilon": 3, "fixture-org/example-gamma": 4})
    diff = tool.compute_diff(a_rows, a_ranks, b_rows, b_ranks)
    check("new ids", [r["id"] for r in diff["new"]] == ["fixture-org/example-epsilon"])
    check("dropped ids", [r["id"] for r in diff["dropped"]] == ["fixture-org/example-delta"])
    check("changed ids ordered by after rank", [c["id"] for c in diff["changed"]] == ["fixture-org/example-beta", "fixture-org/example-alpha", "fixture-org/example-gamma"])
    check("score-only change included", any(c["id"].endswith("gamma") and c["before_rank"] == c["after_rank"] and c["after_score"] == 30.0 for c in diff["changed"]))
    check("unchanged empty", diff["unchanged"] == [])
    check("exact markdown", tool.diff_files(A, B) == EXPECTED)
    check("identical snapshots unchanged", tool.compute_diff(a_rows, a_ranks, a_rows, a_ranks)["unchanged"] != [] and tool.compute_diff(a_rows, a_ranks, a_rows, a_ranks)["changed"] == [])
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "diff.md")
        rc = tool.main([A, B, "--output", out])
        check("CLI --output exits 0", rc == 0)
        with open(out, encoding="utf-8") as fh:
            check("CLI output matches diff_files", fh.read() == EXPECTED)
        bad = os.path.join(tmp, "bad.jsonl")
        with open(bad, "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"id": "no-header"}) + "\n")
        check("missing header exits 2", tool.main([bad, B]) == 2)
        dup = os.path.join(tmp, "dup.jsonl")
        with open(dup, "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"type": "header", "fields": ["id", "trendingScore"], "row_count": 2, "source": "x"}) + "\n")
            fh.write(json.dumps({"id": "a", "trendingScore": 1}) + "\n")
            fh.write(json.dumps({"id": "a", "trendingScore": 2}) + "\n")
        check("duplicate id exits 2", tool.main([dup, B]) == 2)
        check("missing file exits 2", tool.main([A, os.path.join(tmp, "nope.jsonl")]) == 2)
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())

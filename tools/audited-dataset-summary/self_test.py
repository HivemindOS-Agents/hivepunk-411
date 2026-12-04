#!/usr/bin/env python3
"""Self-test for audited-dataset-summary. No args, no network.
Imports summary.py, verifies counts/averages/bands/missing counts
against the copied audited_trending.csv fixture and CLI output.
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import summary as tool

FIXTURE = os.path.join(HERE, "audited_trending.csv")
FAILS = []


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def main():
    check("fixture present", os.path.isfile(FIXTURE))
    rows = tool.load_rows(FIXTURE)
    check("fixture has 8 rows", len(rows) == 8)
    summary = tool.summarize(rows)
    check("row count 8", summary["rows"] == 8)
    check("6 with license", summary["with_license"] == 6)
    check("2 without license", summary["without_license"] == 2)
    check("license rate 75.0", summary["license_rate"] == 75.0)
    check("average score 80.0", summary["average_score"] == 80.0)
    check("bands exact", summary["bands"] == [("0-19", 0), ("20-39", 1), ("40-59", 0), ("60-79", 0), ("80-99", 4), ("100", 3)])
    check("score counts exact", summary["score_counts"] == [(20, 1), (80, 4), (100, 3)])
    check("missing counts exact", summary["missing"] == [("has_license", 2), ("has_card", 2), ("has_description", 1), ("has_language_or_task_tags", 2), ("has_engagement", 1)])
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "summary.md")
        check("CLI exits 0", tool.main([FIXTURE, "--output", out]) == 0)
        check("summary.md written", os.path.isfile(out))
        with open(out, encoding="utf-8") as fh:
            text = fh.read()
        for phrase in ("Rows: 8", "License rate: 75.0%", "Average completeness_score: 80.0", "| 100 | 3 |", "| 80-99 | 4 |", "| has_license | 2 |", "| has_description | 1 |", "| has_engagement | 1 |"):
            check("summary contains %r" % phrase, phrase in text)
        check("CLI missing file exits 2", tool.main([os.path.join(tmp, "nope.csv"), "--output", out]) == 2)
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())

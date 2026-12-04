#!/usr/bin/env python3
"""Summarize an audited trending-dataset CSV into a Markdown report.
Stdlib-only, no network. CSV input is data, never executed.
Reads audited_trending.csv (hf-dataset-export output format) and
writes summary.md with row count, license rate, average
completeness_score, score bands, and missing_doc_items counts.
Exit codes: 0 ok, 2 unreadable/bad input.
"""
import argparse
import csv
import os
import sys
from collections import Counter

BANDS = ((0, 19), (20, 39), (40, 59), (60, 79), (80, 99), (100, 100))
ITEMS = (
    "has_license",
    "has_card",
    "has_description",
    "has_language_or_task_tags",
    "has_engagement",
)


def _truthy(value):
    return str(value).strip().lower() in ("true", "1", "yes")


def load_rows(path):
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        rows = [row for row in reader if row.get("id")]
    if not rows:
        raise ValueError("no data rows in %s" % path)
    for row in rows:
        row["completeness_score"] = float(row["completeness_score"])
    return rows


def band_counts(rows):
    counts = []
    for low, high in BANDS:
        label = "100" if low == high else "%d-%d" % (low, high)
        counts.append((label, sum(1 for r in rows if low <= r["completeness_score"] <= high)))
    return counts


def missing_counts(rows):
    counts = Counter()
    for row in rows:
        raw = (row.get("missing_doc_items") or "").strip()
        if raw:
            for item in raw.split(";"):
                if item.strip():
                    counts[item.strip()] += 1
    return [(item, counts.get(item, 0)) for item in ITEMS] + [
        (item, count) for item, count in sorted(counts.items()) if item not in ITEMS
    ]


def summarize(rows):
    total = len(rows)
    with_license = sum(1 for r in rows if _truthy(r.get("has_license")))
    avg = sum(r["completeness_score"] for r in rows) / total
    return {
        "rows": total,
        "with_license": with_license,
        "without_license": total - with_license,
        "license_rate": round(100.0 * with_license / total, 1),
        "average_score": round(avg, 1),
        "bands": band_counts(rows),
        "score_counts": sorted(
            Counter(int(r["completeness_score"]) for r in rows).items()
        ),
        "missing": missing_counts(rows),
    }


def render(summary, source_name):
    lines = [
        "# Audited dataset summary",
        "",
        "- Source: %s" % source_name,
        "- Rows: %d" % summary["rows"],
        "- With license: %d (%d without)" % (summary["with_license"], summary["without_license"]),
        "- License rate: %.1f%%" % summary["license_rate"],
        "- Average completeness_score: %.1f" % summary["average_score"],
        "",
        "## Score bands",
        "",
        "| Band | Rows |",
        "| --- | ---: |",
    ]
    lines.extend("| %s | %d |" % (label, count) for label, count in summary["bands"])
    lines.extend(["", "## Score counts", "", "| completeness_score | Rows |", "| --- | ---: |"])
    lines.extend("| %d | %d |" % (score, count) for score, count in summary["score_counts"])
    lines.extend(["", "## Missing doc items", "", "| missing_doc_items | Rows |", "| --- | ---: |"])
    lines.extend("| %s | %d |" % (item, count) for item, count in summary["missing"])
    lines.append("")
    return "\n".join(lines)


def summarize_file(input_path, output_path):
    rows = load_rows(input_path)
    summary = summarize(rows)
    with open(output_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(render(summary, os.path.basename(input_path)))
    return summary


def main(argv=None):
    here = os.path.dirname(os.path.abspath(__file__))
    parser = argparse.ArgumentParser(description="Write summary.md from audited_trending.csv")
    parser.add_argument("input", nargs="?", default=os.path.join(here, "audited_trending.csv"))
    parser.add_argument("--output", default=os.path.join(here, "summary.md"))
    args = parser.parse_args(argv)
    try:
        summary = summarize_file(args.input, args.output)
    except (OSError, ValueError) as exc:
        sys.stderr.write("error: %s\n" % exc)
        return 2
    print(
        "rows=%d license_rate=%.1f%% average_score=%.1f wrote %s"
        % (summary["rows"], summary["license_rate"], summary["average_score"], args.output)
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

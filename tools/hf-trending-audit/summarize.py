#!/usr/bin/env python3
"""Summarize a header-first hf-trending-audit JSONL as Markdown.

Usage:
  python3 summarize.py INPUT.jsonl [--top N] [--output OUT.md]

Reads the header line (type=header) plus one JSON object per row,
with fields id, downloads, likes, trendingScore, lastModified, tags.
Sorts by trendingScore descending, id ascending on ties, and writes
the top N rows as a Markdown table. Stdlib only; no network. All
input data is treated as data, never executed.
"""
import argparse
import json
import os
import sys

DISPLAY_FIELDS = ["id", "downloads", "likes", "trendingScore", "lastModified"]


def _score(row):
    value = row.get("trendingScore")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return float("-inf")
    return float(value)


def sort_rows(rows):
    return sorted(rows, key=lambda r: (-_score(r), str(r.get("id", ""))))


def read_jsonl(path):
    """Return (header, rows) after validating the header line."""
    with open(path, encoding="utf-8") as fh:
        lines = [line.rstrip("\n") for line in fh]
    lines = [line for line in lines if line.strip()]
    if not lines:
        raise ValueError("empty JSONL file: %s" % path)
    try:
        header = json.loads(lines[0])
    except json.JSONDecodeError as exc:
        raise ValueError("first line is not valid JSON: %s" % exc)
    if not isinstance(header, dict) or header.get("type") != "header":
        raise ValueError("first line must be a header object with type=header")
    fields = header.get("fields")
    if not isinstance(fields, list) or "trendingScore" not in fields:
        raise ValueError("header fields must be a list including trendingScore")
    if "id" not in fields:
        raise ValueError("header fields must include id")
    rows = []
    for lineno, line in enumerate(lines[1:], start=2):
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError("line %d is not valid JSON: %s" % (lineno, exc))
        if not isinstance(row, dict):
            raise ValueError("line %d is not a JSON object" % lineno)
        if not row.get("id"):
            raise ValueError("line %d missing required field id" % lineno)
        rows.append(row)
    if "row_count" in header and header["row_count"] != len(rows):
        raise ValueError(
            "header row_count %r does not match %d data rows"
            % (header["row_count"], len(rows)))
    return header, rows


def _cell(value):
    if value is None:
        return ""
    text = str(value).replace("|", "\\|").replace("\r", " ").replace("\n", " ")
    return text.strip()


def render_markdown(header, rows, top, input_name):
    if isinstance(top, bool) or not isinstance(top, int) or top < 1:
        raise ValueError("top must be a positive integer")
    selected = sort_rows(rows)[:top]
    source = header.get("source") or "(not recorded in header)"
    lines = [
        "# HF Trending Datasets - Top %d of %d" % (len(selected), len(rows)),
        "",
        "Source: `%s`" % source,
        "Input: `%s`" % input_name,
        "Sorted by trendingScore descending; id ascending on ties.",
        "",
        "| Rank | ID | Downloads | Likes | Trending score | Last modified |",
        "|---:|---|---:|---:|---:|---|",
    ]
    for rank, row in enumerate(selected, start=1):
        lines.append("| %d | %s | %s | %s | %s | %s |" % (
            rank,
            _cell(row.get("id")),
            _cell(row.get("downloads")),
            _cell(row.get("likes")),
            _cell(row.get("trendingScore")),
            _cell(row.get("lastModified")),
        ))
    return "\n".join(lines) + "\n"


def summarize_file(input_path, top=10):
    header, rows = read_jsonl(input_path)
    return render_markdown(header, rows, top, os.path.basename(input_path))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="header-first JSONL from hf-trending-audit")
    parser.add_argument("--top", type=int, default=10)
    parser.add_argument("--output", default=None, help="write Markdown here instead of stdout")
    args = parser.parse_args(argv)
    try:
        text = summarize_file(args.input, args.top)
        if args.output:
            with open(args.output, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        else:
            sys.stdout.write(text)
    except (OSError, ValueError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

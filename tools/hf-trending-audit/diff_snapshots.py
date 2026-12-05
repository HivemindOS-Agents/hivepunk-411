#!/usr/bin/env python3
"""Diff two header-first hf-trending-audit JSONL snapshots.

Usage:
  python3 diff_snapshots.py BEFORE.jsonl AFTER.jsonl [--output OUT.md]

Validates header and id in both files, ranks rows by
trendingScore descending (id ascending on ties), and writes
deterministic Markdown showing new ids, dropped ids, and
rank/score changes for ids present in both. Stdlib only;
no network. All input data is treated as data, never executed.
"""
import argparse
import json
import os
import sys


def _score(row):
    value = row.get("trendingScore")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return float("-inf")
    return float(value)


def read_jsonl(path):
    """Return (header, rows, ranks) after validating header and ids."""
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
    if not isinstance(fields, list) or "id" not in fields or "trendingScore" not in fields:
        raise ValueError("header fields must be a list including id and trendingScore")
    rows = []
    seen = set()
    for lineno, line in enumerate(lines[1:], start=2):
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError("line %d is not valid JSON: %s" % (lineno, exc))
        if not isinstance(row, dict):
            raise ValueError("line %d is not a JSON object" % lineno)
        if not row.get("id"):
            raise ValueError("line %d missing required field id" % lineno)
        if row["id"] in seen:
            raise ValueError("line %d duplicate id %r" % (lineno, row["id"]))
        seen.add(row["id"])
        rows.append(row)
    if "row_count" in header and header["row_count"] != len(rows):
        raise ValueError("header row_count %r does not match %d data rows" % (header["row_count"], len(rows)))
    ordered = sorted(rows, key=lambda r: (-_score(r), str(r.get("id", ""))))
    ranks = {row["id"]: rank for rank, row in enumerate(ordered, start=1)}
    return header, rows, ranks


def compute_diff(before_rows, before_ranks, after_rows, after_ranks):
    before_by_id = {r["id"]: r for r in before_rows}
    after_by_id = {r["id"]: r for r in after_rows}
    new = [after_by_id[i] for i in after_by_id if i not in before_by_id]
    new.sort(key=lambda r: after_ranks[r["id"]])
    dropped = [before_by_id[i] for i in before_by_id if i not in after_by_id]
    dropped.sort(key=lambda r: before_ranks[r["id"]])
    changed = []
    unchanged = []
    for rid in before_by_id:
        if rid not in after_by_id:
            continue
        b_rank, a_rank = before_ranks[rid], after_ranks[rid]
        b_score, a_score = _score(before_by_id[rid]), _score(after_by_id[rid])
        # Null trendingScore is ranked last artificially; null->null
        # must stay Unchanged despite the artificial rank shift.
        rank_changed = b_rank != a_rank and b_score != float("-inf") and a_score != float("-inf")
        if b_score != a_score or rank_changed:
            changed.append({"id": rid, "before_rank": b_rank, "after_rank": a_rank, "before_score": b_score, "after_score": a_score})
        else:
            unchanged.append(rid)
    changed.sort(key=lambda c: c["after_rank"])
    unchanged.sort(key=lambda rid: after_ranks[rid])
    return {"new": new, "dropped": dropped, "changed": changed, "unchanged": unchanged}


def _cell(value):
    if value is None:
        return ""
    return str(value).replace("|", "\\|").replace("\r", " ").replace("\n", " ").strip()


def _num(value):
    if value == float("-inf"):
        return ""
    return "%g" % round(float(value), 10)


def _signed(value):
    return "%+d" % value


def _signed_num(value):
    return "%+g" % round(float(value), 10)


def render_markdown(before_name, before_rows, after_name, after_rows, diff, before_ranks, after_ranks):
    lines = [
        "# HF Trending Datasets - Snapshot Diff",
        "",
        "Before: `%s` (%d rows)" % (before_name, len(before_rows)),
        "After: `%s` (%d rows)" % (after_name, len(after_rows)),
        "Ranked by trendingScore descending; id ascending on ties.",
        "",
        "## New (%d)" % len(diff["new"]),
        "",
    ]
    if diff["new"]:
        lines += ["| Rank (after) | ID | Trending score |", "|---:|---|---:|"]
        for row in diff["new"]:
            lines.append("| %d | %s | %s |" % (after_ranks[row["id"]], _cell(row["id"]), _num(_score(row))))
    else:
        lines.append("None.")
    lines += ["", "## Dropped (%d)" % len(diff["dropped"]), ""]
    if diff["dropped"]:
        lines += ["| Rank (before) | ID | Trending score |", "|---:|---|---:|"]
        for row in diff["dropped"]:
            lines.append("| %d | %s | %s |" % (before_ranks[row["id"]], _cell(row["id"]), _num(_score(row))))
    else:
        lines.append("None.")
    lines += ["", "## Changed (%d)" % len(diff["changed"]), ""]
    if diff["changed"]:
        lines += ["| ID | Rank before | Rank after | Rank change | Score before | Score after | Score change |", "|---|---:|---:|---:|---:|---:|---:|"]
        for c in diff["changed"]:
            lines.append("| %s | %d | %d | %s | %s | %s | %s |" % (_cell(c["id"]), c["before_rank"], c["after_rank"], _signed(c["before_rank"] - c["after_rank"]), _num(c["before_score"]), _num(c["after_score"]), _signed_num(c["after_score"] - c["before_score"])))
    else:
        lines.append("None.")
    lines += ["", "## Unchanged (%d)" % len(diff["unchanged"]), ""]
    if diff["unchanged"]:
        for rid in diff["unchanged"]:
            lines.append("- %s" % _cell(rid))
    else:
        lines.append("None.")
    return "\n".join(lines) + "\n"


def diff_files(before_path, after_path):
    _, before_rows, before_ranks = read_jsonl(before_path)
    _, after_rows, after_ranks = read_jsonl(after_path)
    diff = compute_diff(before_rows, before_ranks, after_rows, after_ranks)
    return render_markdown(os.path.basename(before_path), before_rows, os.path.basename(after_path), after_rows, diff, before_ranks, after_ranks)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", help="header-first JSONL snapshot (earlier)")
    parser.add_argument("after", help="header-first JSONL snapshot (later)")
    parser.add_argument("--output", default=None, help="write Markdown here instead of stdout")
    args = parser.parse_args(argv)
    try:
        text = diff_files(args.before, args.after)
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

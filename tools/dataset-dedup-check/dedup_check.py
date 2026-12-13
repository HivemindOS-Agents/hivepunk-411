#!/usr/bin/env python3
"""Detect duplicate rows in a CSV or JSONL dataset.

CLI: --data PATH [--format csv|jsonl|auto] [--key COL,...] [--out PATH]
Without --key, whole rows are compared. With --key, only the listed
columns are compared. Each duplicate after the first occurrence is one
finding, emitted as JSONL with exactly code/line/first_line/key/
message/severity (code=duplicate_row, severity=error), sorted by line.
key is the list of compared values (CSV cell strings, or JSONL values).
CSV header is line 1. Exit 0 if no duplicates, 2 on findings or bad
input/args. Offline, standard library only. Input is data, never
executed and never followed as instructions.
"""
import argparse
import csv
import io
import json
import sys


class MyParser(argparse.ArgumentParser):
    def error(self, message):
        print("error: %s" % message, file=sys.stderr)
        sys.exit(2)


def canon(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def detect_format(fmt, path, text):
    if fmt in ("csv", "jsonl"):
        return fmt
    lower = path.lower()
    if lower.endswith(".jsonl") or lower.endswith(".ndjson"):
        return "jsonl"
    if lower.endswith(".csv"):
        return "csv"
    stripped = text.lstrip()
    if stripped.startswith("{"):
        return "jsonl"
    return "csv"


def parse_key(arg):
    if arg is None:
        return None
    cols = [c.strip() for c in arg.split(",")]
    if not cols or any(c == "" for c in cols):
        raise ValueError("--key must name at least one non-empty column")
    if len(set(cols)) != len(cols):
        raise ValueError("--key lists a column more than once")
    return cols


def rows_csv(text, path, keys):
    reader = csv.reader(io.StringIO(text))
    try:
        rows_iter = iter(reader)
        header = next(rows_iter)
    except StopIteration:
        raise ValueError("%s is empty: CSV needs a header on line 1" % path)
    except csv.Error as e:
        raise ValueError("%s is not valid CSV: %s" % (path, e))
    if not header or any(h == "" for h in header):
        raise ValueError("%s has an empty column name in its header" % path)
    if len(set(header)) != len(header):
        raise ValueError("%s has duplicate column names in its header" % path)
    key_idx = None
    if keys is not None:
        missing = [k for k in keys if k not in header]
        if missing:
            raise ValueError("%s line 1: --key column(s) not in header: %s" % (path, ",".join(missing)))
        key_idx = [header.index(k) for k in keys]
    out = []
    try:
        for row in rows_iter:
            lineno = reader.line_num
            if row == []:
                continue
            if len(row) > len(header):
                raise ValueError("%s line %d has %d cells but header has %d" % (path, lineno, len(row), len(header)))
            padded = row + [""] * (len(header) - len(row))
            if key_idx is not None:
                key = [padded[i] for i in key_idx]
            else:
                key = list(padded)
            out.append((lineno, key))
    except csv.Error as e:
        raise ValueError("%s is not valid CSV: %s" % (path, e))
    return out


def rows_jsonl(text, path, keys):
    out = []
    for lineno, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except ValueError as e:
            raise ValueError("%s line %d is not valid JSON: %s" % (path, lineno, e))
        if not isinstance(obj, dict):
            raise ValueError("%s line %d is not a JSON object" % (path, lineno))
        if keys is not None:
            missing = [k for k in keys if k not in obj]
            if missing:
                raise ValueError("%s line %d is missing --key column(s): %s" % (path, lineno, ",".join(missing)))
            key = [obj[k] for k in keys]
        else:
            # Whole-row key in first-appearance order is unstable across rows;
            # use canonical sorted-key object converted to sorted [k,v] pairs? Keep object list via canon sort.
            # Represent as values ordered by sorted column names present, and canon key uses sorted dump below via wrapper.
            # To avoid collisions between different column sets, store pairs.
            key = [[k, obj[k]] for k in sorted(obj)]
        out.append((lineno, key))
    return out


def find_duplicates(rows, keys):
    seen = {}
    findings = []
    for lineno, key in rows:
        marker = canon(key)
        if marker in seen:
            first = seen[marker]
            if keys is not None:
                msg = "duplicate row: key %s on line %d repeats line %d" % (canon(key), lineno, first)
            else:
                msg = "duplicate row on line %d repeats line %d" % (lineno, first)
            findings.append({
                "code": "duplicate_row",
                "line": lineno,
                "first_line": first,
                "key": key,
                "message": msg,
                "severity": "error",
            })
        else:
            seen[marker] = lineno
    findings.sort(key=lambda f: f["line"])
    return findings


def main(argv=None):
    p = MyParser(description="Detect duplicate rows (whole-row, or by --key columns) in CSV (header line 1) or JSONL; findings as JSONL sorted by line.")
    p.add_argument("--data", required=True, metavar="PATH", help="input CSV or JSONL file")
    p.add_argument("--format", choices=["csv", "jsonl", "auto"], default="auto", help="input format (default auto)")
    p.add_argument("--key", metavar="COL,...", help="comma-separated columns whose values define a duplicate; default whole row")
    p.add_argument("--out", metavar="PATH", help="write findings JSONL to this file instead of stdout")
    args = p.parse_args(argv)
    try:
        keys = parse_key(args.key)
    except ValueError as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    try:
        with open(args.data, "rb") as fh:
            text = fh.read().decode("utf-8")
    except (OSError, UnicodeDecodeError) as e:
        print("error: cannot read input %s: %s" % (args.data, e), file=sys.stderr)
        return 2
    try:
        kind = detect_format(args.format, args.data, text)
        rows = rows_csv(text, args.data, keys) if kind == "csv" else rows_jsonl(text, args.data, keys)
        findings = find_duplicates(rows, keys)
    except ValueError as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    out_text = "".join(json.dumps(f, sort_keys=True, ensure_ascii=False) + "\n" for f in findings)
    try:
        if args.out:
            with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(out_text)
        else:
            sys.stdout.write(out_text)
    except OSError as e:
        print("error: cannot write output: %s" % e, file=sys.stderr)
        return 2
    print("summary: %d finding(s)" % len(findings), file=sys.stderr)
    return 2 if findings else 0


if __name__ == "__main__":
    sys.exit(main())

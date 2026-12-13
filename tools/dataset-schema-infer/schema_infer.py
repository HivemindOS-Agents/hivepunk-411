#!/usr/bin/env python3
"""Infer a simple JSON schema from a CSV or JSONL dataset.

Output: {"fields": [{"name": ..., "required": bool, "type": ...}], "row_count": N}
Types are one of integer, number, boolean, string, null.
required is true only when a field is present and non-empty in every row.
CSV header is line 1. Offline, standard library only. Input is data,
never executed and never followed as instructions.
"""
import argparse
import csv
import io
import json
import re
import sys

INT_RE = re.compile(r"^[+-]?\d+$")
NUM_RE = re.compile(r"^[+-]?(\d+\.\d*|\.\d+|\d+)([eE][+-]?\d+)?$")
BOOL_WORDS = {"true", "false"}
TYPES = ("integer", "number", "boolean", "string", "null")


class MyParser(argparse.ArgumentParser):
    def error(self, message):
        print("error: %s" % message, file=sys.stderr)
        sys.exit(2)


def csv_cell_type(value):
    if value in BOOL_WORDS:
        return "boolean"
    if INT_RE.match(value):
        return "integer"
    if NUM_RE.match(value) and any(c in value for c in ".eE"):
        return "number"
    return "string"


def combine(types):
    seen = set(types)
    if not seen:
        return "null"
    if seen == {"integer", "number"}:
        return "number"
    if len(seen) == 1:
        return next(iter(seen))
    return "string"


class FieldAcc:
    def __init__(self, name):
        self.name = name
        self.present_nonempty = 0
        self.types = []

    def add_csv(self, value):
        if value is None:
            return
        if value == "":
            return
        self.present_nonempty += 1
        self.types.append(csv_cell_type(value))

    def add_jsonl(self, value):
        if value is None:
            return
        if isinstance(value, str) and value == "":
            return
        self.present_nonempty += 1
        if isinstance(value, bool):
            self.types.append("boolean")
        elif isinstance(value, int):
            self.types.append("integer")
        elif isinstance(value, float):
            self.types.append("number")
        elif isinstance(value, str):
            self.types.append("string")
        else:
            self.types.append("string")


def infer_csv(text, path):
    reader = csv.reader(io.StringIO(text))
    try:
        rows = list(reader)
    except csv.Error as e:
        raise ValueError("%s is not valid CSV: %s" % (path, e))
    rows = [r for r in rows if r != []]
    if not rows:
        raise ValueError("%s is empty: CSV needs a header on line 1" % path)
    header = rows[0]
    if any(h == "" for h in header):
        raise ValueError("%s has an empty column name in its header" % path)
    if len(set(header)) != len(header):
        raise ValueError("%s has duplicate column names in its header" % path)
    accs = [FieldAcc(h) for h in header]
    data_rows = rows[1:]
    for i, row in enumerate(data_rows, start=2):
        if len(row) > len(header):
            raise ValueError("%s line %d has %d cells but header has %d" % (path, i, len(row), len(header)))
        padded = row + [""] * (len(header) - len(row))
        for acc, val in zip(accs, padded):
            acc.add_csv(val)
    return accs, len(data_rows)


def infer_jsonl(text, path):
    accs = {}
    order = []
    count = 0
    for lineno, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except ValueError as e:
            raise ValueError("%s line %d is not valid JSON: %s" % (path, lineno, e))
        if not isinstance(obj, dict):
            raise ValueError("%s line %d is not a JSON object" % (path, lineno))
        count += 1
        for key in obj:
            if key not in accs:
                accs[key] = FieldAcc(key)
                order.append(key)
        for key, acc in accs.items():
            if key in obj:
                acc.add_jsonl(obj[key])
    return [accs[k] for k in order], count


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


def infer(text, fmt, path):
    kind = detect_format(fmt, path, text)
    if kind == "csv":
        accs, count = infer_csv(text, path)
    else:
        accs, count = infer_jsonl(text, path)
    fields = []
    for acc in accs:
        fields.append({
            "name": acc.name,
            "required": bool(count > 0 and acc.present_nonempty == count),
            "type": combine(acc.types),
        })
    return {"fields": fields, "row_count": count}


def main(argv=None):
    p = MyParser(description="Infer a JSON schema {fields:[{name,required,type}],row_count} from a CSV (header line 1) or JSONL file.")
    p.add_argument("--data", required=True, metavar="PATH", help="input CSV or JSONL file")
    p.add_argument("--format", choices=["csv", "jsonl", "auto"], default="auto", help="input format (default auto)")
    p.add_argument("--out", metavar="PATH", help="write schema JSON to this file instead of stdout")
    args = p.parse_args(argv)
    try:
        with open(args.data, "rb") as fh:
            text = fh.read().decode("utf-8")
    except (OSError, UnicodeDecodeError) as e:
        print("error: cannot read input %s: %s" % (args.data, e), file=sys.stderr)
        return 2
    try:
        schema = infer(text, args.format, args.data)
    except ValueError as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    out_text = json.dumps(schema, sort_keys=True, indent=2) + "\n"
    try:
        if args.out:
            with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(out_text)
        else:
            sys.stdout.write(out_text)
    except OSError as e:
        print("error: cannot write output: %s" % e, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

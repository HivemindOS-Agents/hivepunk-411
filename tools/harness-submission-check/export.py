#!/usr/bin/env python3
"""Export harness-submission-fixtures records to JSONL and CSV.
Stdlib-only, no network. Input is data, never executed.
"""
import argparse, csv, json, os, sys

FIELDS = ("name", "repo_url", "run_command", "license")
RECORD_FIELDS = ("id", "source_format", "name", "repo_url", "run_command", "license", "expected_missing", "expected_valid", "notes")

def load_records(path):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict) or not isinstance(data.get("records"), list):
        raise ValueError("input must be an object with a 'records' list")
    return data

def record_to_row(record):
    sub = record.get("submission") if isinstance(record.get("submission"), dict) else {}
    row = {
        "id": record.get("id"),
        "source_format": record.get("source_format"),
        "name": sub.get("name"),
        "repo_url": sub.get("repo_url"),
        "run_command": sub.get("run_command"),
        "license": sub.get("license"),
        "expected_missing": record.get("expected_missing", []),
        "expected_valid": record.get("expected_valid"),
        "notes": record.get("notes", ""),
    }
    return row

def rows_for(data):
    return [record_to_row(r) for r in data["records"]]

def export_jsonl(data, path):
    rows = rows_for(data)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    return rows

def export_csv(data, path):
    rows = rows_for(data)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(RECORD_FIELDS))
        writer.writeheader()
        for row in rows:
            out = dict(row)
            out["expected_missing"] = ";".join(out.get("expected_missing") or [])
            out["expected_valid"] = "true" if out.get("expected_valid") else "false"
            writer.writerow(out)
    return rows

def export(data, jsonl_path=None, csv_path=None):
    exported = {}
    if jsonl_path:
        exported["jsonl"] = export_jsonl(data, jsonl_path)
    if csv_path:
        exported["csv"] = export_csv(data, csv_path)
    return exported

def main(argv=None):
    p = argparse.ArgumentParser(description="Convert fixtures.json to JSONL and CSV.")
    p.add_argument("input", nargs="?", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures.json"))
    p.add_argument("--jsonl", default=None, help="output .jsonl path")
    p.add_argument("--csv", default=None, help="output .csv path")
    args = p.parse_args(argv)
    if not args.jsonl and not args.csv:
        p.error("give at least one of --jsonl / --csv")
    try:
        data = load_records(args.input)
        result = export(data, args.jsonl, args.csv)
    except (OSError, ValueError) as exc:
        sys.stderr.write("error: %s\n" % exc)
        return 2
    for kind, rows in result.items():
        print("wrote %s (%d records)" % (args.jsonl if kind == "jsonl" else args.csv, len(rows)))
    return 0

if __name__ == "__main__":
    sys.exit(main())

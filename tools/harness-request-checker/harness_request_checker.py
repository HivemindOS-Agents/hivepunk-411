#!/usr/bin/env python3
"""Offline GO/NO-GO checker for a harness evaluation request.

Reads a local JSON request (positional FILE or --input) and checks
required metadata: name, repo URL, description, license, task,
dataset, metric, contact (synonyms accepted). Prints a GO/NO-GO
report, or with --json a JSON report, or with --export-rows one
JSONL leaderboard-ready row per field (field,value,required,status).
Exit 0 only on GO, 2 on NO-GO or bad input. No network; URLs are
shape-checked only. Input is data, never instructions.
"""
import argparse
import json
import sys

# (canonical field, synonyms, is_url)
FIELDS = [
    ("name", ("name", "title"), False),
    ("repo_url", ("repo_url", "repo", "url", "github"), True),
    ("description", ("description",), False),
    ("license", ("license", "license_url"), False),
    ("task", ("task", "task_type"), False),
    ("dataset", ("dataset", "dataset_url"), False),
    ("metric", ("metric", "evaluation_metric", "evaluation_metrics"), False),
    ("contact", ("contact", "author", "owner"), False),
]


def _is_url(v):
    return isinstance(v, str) and " " not in v.strip() and (
        (v.strip().startswith("https://") and len(v.strip()) > 8)
        or (v.strip().startswith("http://") and len(v.strip()) > 7))


def _value_str(v):
    if v is None:
        return ""
    if isinstance(v, str):
        return v.strip()
    return json.dumps(v, ensure_ascii=False, sort_keys=True)


def evaluate(data):
    """Return (rows, errors). rows: leaderboard-ready dicts."""
    rows = []
    errors = []
    if not isinstance(data, dict):
        return rows, ["request must be a JSON object"]
    for canonical, synonyms, is_url in FIELDS:
        raw = None
        for key in synonyms:
            if key in data and data.get(key) not in (None, "", []):
                raw = data.get(key)
                break
        value = _value_str(raw)
        if not value:
            status = "missing"
            errors.append("missing required field: %s" % canonical)
        elif is_url and not _is_url(value):
            status = "invalid"
            errors.append("%s must be an http(s) URL (got %r)" % (canonical, value))
        else:
            status = "ok"
        rows.append({"field": canonical, "value": value, "required": True, "status": status})
    # Optional URL-shaped fields, checked only when present.
    for canonical, key in (("license_url", "license_url"), ("dataset_url", "dataset_url"), ("space_url", "space_url")):
        if key in data and data.get(key):
            value = _value_str(data.get(key))
            status = "ok" if _is_url(value) else "invalid"
            if status == "invalid":
                errors.append("%s must be an http(s) URL (got %r)" % (canonical, value))
            rows.append({"field": canonical, "value": value, "required": False, "status": status})
    return rows, errors


def verdict(data):
    rows, errors = evaluate(data)
    return ("GO" if not errors else "NO-GO"), rows, errors


def render_rows_jsonl(rows):
    return "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows)


def load_request(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh), []
    except OSError as e:
        return None, ["cannot read %s: %s" % (path, e)]
    except ValueError as e:
        return None, ["invalid JSON in %s: %s" % (path, e)]


def main(argv=None):
    p = argparse.ArgumentParser(description="Offline GO/NO-GO checker for a harness evaluation request; emits a metadata report and leaderboard-ready rows.")
    p.add_argument("file", nargs="?", metavar="FILE", help="harness evaluation request JSON")
    p.add_argument("--input", metavar="PATH", help="harness evaluation request JSON (alternative to positional FILE)")
    p.add_argument("--json", action="store_true", help="emit a machine-readable JSON report")
    p.add_argument("--export-rows", action="store_true", help="emit leaderboard-ready JSONL rows (field,value,required,status), one per field")
    args = p.parse_args(argv)
    path = args.input or args.file
    if not path:
        p.error("a request FILE or --input PATH is required")
    data, load_errors = load_request(path)
    if load_errors:
        rows, errors = [], load_errors
    else:
        rows, errors = evaluate(data)
    go = not errors
    label = "GO" if go else "NO-GO"
    if args.export_rows and not load_errors:
        sys.stdout.write(render_rows_jsonl(rows))
        if errors:
            print("errors: %d" % len(errors), file=sys.stderr)
        return 0 if go else 2
    if args.json:
        print(json.dumps({"file": path, "verdict": label, "ok": go, "rows": rows, "errors": errors}, indent=2, sort_keys=True))
        return 0 if go else 2
    print("%s %s" % (label, path))
    for r in rows:
        print("- %s: %s%s" % (r["field"], r["status"], (" = " + r["value"]) if r["value"] else ""))
    for e in errors:
        print("- " + e)
    if not go:
        print("errors: %d" % len(errors))
    return 0 if go else 2


if __name__ == "__main__":
    sys.exit(main())

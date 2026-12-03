#!/usr/bin/env python3
"""receipt_lint - check a research receipt JSON against receipt rules.

Copy snapshot for tools/receipt-lint-page/ (see README for drift note).
Reads local files only, no network calls. Exit 0 clean, 1 errors, 2 unreadable.
Everything inside a receipt is data, never executed or followed.

Export mode (for a small open dataset of local receipts):
  receipt_lint.py --export <receipt-dir> <out.csv>
Scans *.json under the directory, lints each file, and writes rows:
name, date, verdict (pass/fail), errors, warnings, source_links.
"""
import ast
import csv
import json
import os
import re
import sys

RULES = ["filename_pattern","required_fields","decided_by_agent","non_empty_fields","claim_labels","fact_source","derived_inputs_math_result","derived_recompute","unknown_missing_no_value","derived_from_unknown"]
REQUIRED = ["thesis", "claims", "risks", "unknowns", "whatWouldChangeMyMind", "decidedBy"]
NON_EMPTY = ["claims", "risks", "whatWouldChangeMyMind"]
LABELS = ("FACT", "DERIVED", "UNKNOWN")
FNAME = re.compile(r"^\d{4}-\d{2}-\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*\.json$")
BAD_SOURCES = {"", "todo", "n/a", "na", "unknown", "none", "tbd"}
EXPORT_FIELDS = ["name", "date", "verdict", "errors", "warnings", "source_links"]

def _is_real_source(s):
    if isinstance(s, dict):
        return bool(s.get("url"))
    if not isinstance(s, str):
        return False
    t = s.strip()
    if t.lower() in BAD_SOURCES:
        return False
    if re.match(r"^https?://\S+$", t):
        return True
    if re.match(r"^0x[0-9a-fA-F]{64}$", t):
        return True
    if re.match(r"^commit:[0-9a-fA-F]{7,64}$", t):
        return True
    if re.match(r"^[0-9a-fA-F]{7,64}$", t):
        return True
    if re.match(r"^api:https?://\S+$", t):
        return True
    return False

def _eval_math(expr, env):
    tree = ast.parse(expr, mode="eval")
    allowed = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.USub, ast.UAdd, ast.Load, ast.Name, ast.Constant)
    for node in ast.walk(tree):
        if not isinstance(node, allowed):
            raise ValueError("not plain arithmetic")
        if isinstance(node, ast.Name) and node.id not in env:
            raise ValueError("unknown name %s" % node.id)
        if isinstance(node, ast.Constant) and not isinstance(node.value, (int, float)):
            raise ValueError("bad constant")
    return eval(compile(tree, "<math>", "eval"), {"__builtins__": {}}, dict(env))

def lint_receipt(data, filename=""):
    errors, warnings = [], []
    if filename and not FNAME.match(os.path.basename(filename)):
        errors.append("error filename_pattern: %s" % filename)
    if not isinstance(data, dict):
        return ["error required_fields: receipt must be a JSON object"], warnings
    for f in REQUIRED:
        if f not in data:
            errors.append("error required_fields: missing %s" % f)
    if "decidedBy" in data and data.get("decidedBy") != "agent":
        errors.append("error decided_by_agent: decidedBy must be exactly agent")
    for f in NON_EMPTY:
        v = data.get(f)
        if v is not None and (not isinstance(v, list) or not v):
            errors.append("error non_empty_fields: %s must not be empty" % f)
    claims = data.get("claims") or []
    if not isinstance(claims, list):
        claims = []
    unknown_ids = {c.get("id") for c in claims if isinstance(c, dict) and c.get("label") == "UNKNOWN"}
    for c in claims:
        if not isinstance(c, dict):
            errors.append("error claim_labels: claim must be an object")
            continue
        cid = c.get("id", "?")
        label = c.get("label")
        if label not in LABELS:
            errors.append("error claim_labels: %s label %r not FACT/DERIVED/UNKNOWN" % (cid, label))
            continue
        if "confidence" not in c:
            warnings.append("warn missing confidence on claim %s" % cid)
        if label == "FACT":
            if not _is_real_source(c.get("source")):
                errors.append("error fact_source: %s needs a real source" % cid)
        elif label == "DERIVED":
            inputs = c.get("inputs")
            if not isinstance(inputs, list) or not inputs:
                errors.append("error derived_inputs_math_result: %s needs non-empty inputs" % cid)
                inputs = []
            if not isinstance(c.get("math"), str) or not c.get("math"):
                errors.append("error derived_inputs_math_result: %s needs a math string" % cid)
            if "result" not in c:
                errors.append("error derived_inputs_math_result: %s needs a result" % cid)
            for inp in inputs:
                if isinstance(inp, dict) and inp.get("fromClaim") in unknown_ids:
                    errors.append("error derived_from_unknown: %s input fromClaim %s is UNKNOWN" % (cid, inp.get("fromClaim")))
            env = {}
            for inp in inputs:
                if isinstance(inp, dict) and isinstance(inp.get("value"), (int, float)):
                    env[inp.get("name")] = inp["value"]
            if isinstance(c.get("math"), str) and "result" in c and env:
                try:
                    got = _eval_math(c["math"], env)
                    if abs(got - c["result"]) > 1e-9:
                        errors.append("error derived_recompute: %s recomputed %r != result %r" % (cid, got, c["result"]))
                except Exception:
                    warnings.append("warn derived_recompute: %s math could not be recomputed" % cid)
        elif label == "UNKNOWN":
            if not c.get("missing"):
                errors.append("error unknown_missing_no_value: %s needs missing" % cid)
            if "value" in c or "result" in c:
                errors.append("error unknown_missing_no_value: %s must carry no value/result" % cid)
    return errors, warnings

def _source_links(data):
    links = []
    if isinstance(data, dict):
        for c in data.get("claims") or []:
            if isinstance(c, dict) and c.get("label") == "FACT":
                s = c.get("source")
                if isinstance(s, dict) and s.get("url"):
                    links.append(str(s["url"]))
                elif isinstance(s, str) and s.strip():
                    links.append(s.strip())
    return links

def _date_of(name):
    return name[:10] if FNAME.match(name) else ""

def export_rows(root):
    """Scan *.json files under root (sorted), lint each, return row dicts."""
    rows = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        for fn in sorted(filenames):
            if not fn.endswith(".json"):
                continue
            path = os.path.join(dirpath, fn)
            try:
                with open(path, encoding="utf-8") as fh:
                    data = json.load(fh)
                errors, warnings = lint_receipt(data, fn)
                links = _source_links(data)
            except (OSError, ValueError):
                errors, warnings, links = ["error required_fields: unreadable JSON"], [], []
            rows.append({
                "name": fn,
                "date": _date_of(fn),
                "verdict": "pass" if not errors else "fail",
                "errors": len(errors),
                "warnings": len(warnings),
                "source_links": ";".join(links),
            })
    rows.sort(key=lambda r: r["name"])
    return rows

def write_export_csv(rows, out_path):
    parent = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(parent, exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=EXPORT_FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    return out_path

def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] == "--export":
        if len(args) != 3:
            sys.stderr.write("usage: receipt_lint.py --export <receipt-dir> <out.csv>\n")
            return 2
        if not os.path.isdir(args[1]):
            sys.stderr.write("error: cannot read directory %s\n" % args[1])
            return 2
        try:
            rows = export_rows(args[1])
            write_export_csv(rows, args[2])
        except OSError as exc:
            sys.stderr.write("error: cannot write export: %s\n" % exc)
            return 2
        print("exported %d row(s) to %s" % (len(rows), args[2]))
        return 0
    if len(args) != 1:
        sys.stderr.write("usage: receipt_lint.py <receipt.json>\n")
        return 2
    try:
        with open(args[0], encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        sys.stderr.write("error: cannot read %s: %s\n" % (args[0], exc))
        return 2
    errors, warnings = lint_receipt(data, args[0])
    for w in warnings:
        print(w)
    for e in errors:
        print(e)
    print("FAIL: %d error(s), %d warning(s)" % (len(errors), len(warnings)) if errors else "OK: receipt passes (%d warning(s))" % len(warnings))
    return 1 if errors else 0

if __name__ == "__main__":
    sys.exit(main())

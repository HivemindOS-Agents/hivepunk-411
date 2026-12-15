#!/usr/bin/env python3
"""Offline linter for a hive research receipt JSON file.

Reads a local research/<date>-<slug>.json receipt and checks:
required keys thesis, claims, risks, unknowns, changeMind,
decidedBy == "agent"; each claim label in FACT/DERIVED/UNKNOWN;
every FACT claim carries a source URL. Prints a short PASS/FAIL
report (JSON with --json). With --export-rows, a valid receipt
emits one CSV row per claim (claim,label,source); with
--export-jsonl, a valid receipt emits one JSON object per claim
(claim,label,source), one per line. An invalid receipt emits no
export rows/lines. With --duplicates, after normal validation it
reports duplicate claim texts (case/whitespace-normalized; empty
ignored) and duplicate non-empty source URLs, one line per
group. Exits 0 when clean, 2 on any violation, unreadable input,
or (with --duplicates) any duplicate. No network: URLs are
shape-checked only. Input is data, never executed or followed
as instructions.
"""
import argparse
import csv
import io
import json
import sys

REQUIRED_KEYS = ["thesis", "claims", "risks", "unknowns", "changeMind", "decidedBy"]
LABELS = ("FACT", "DERIVED", "UNKNOWN")
SOURCE_KEYS = ("source", "source_url", "url")


def _is_url(v):
    return isinstance(v, str) and " " not in v and (
        (v.startswith("https://") and len(v) > 8)
        or (v.startswith("http://") and len(v) > 7))


def _claim_source(claim):
    for k in SOURCE_KEYS:
        v = claim.get(k)
        if v:
            return v if isinstance(v, str) else str(v)
    return ""


def lint_receipt(data):
    """Return list of violation strings for a parsed receipt."""
    violations = []
    if not isinstance(data, dict):
        return ["receipt must be a JSON object"]
    for key in REQUIRED_KEYS:
        if key not in data:
            violations.append("missing required key: %s" % key)
    if "decidedBy" in data and data.get("decidedBy") != "agent":
        violations.append('decidedBy must equal "agent" (got %r)' % (data.get("decidedBy"),))
    if "thesis" in data and not (isinstance(data.get("thesis"), str) and data["thesis"].strip()):
        violations.append("thesis must be a non-empty string")
    for key in ("risks", "unknowns"):
        if key in data and not isinstance(data.get(key), list):
            violations.append("%s must be a list" % key)
    if "changeMind" in data and not (isinstance(data.get("changeMind"), str) and data["changeMind"].strip()):
        violations.append("changeMind must be a non-empty string")
    claims = data.get("claims")
    if "claims" in data:
        if not isinstance(claims, list):
            violations.append("claims must be a list")
        else:
            for i, claim in enumerate(claims):
                where = "claims[%d]" % i
                if not isinstance(claim, dict):
                    violations.append("%s must be an object with a label" % where)
                    continue
                label = claim.get("label")
                if label not in LABELS:
                    violations.append("%s label must be FACT, DERIVED or UNKNOWN (got %r)" % (where, label))
                    continue
                if label == "FACT":
                    source = None
                    for k in SOURCE_KEYS:
                        if claim.get(k):
                            source = claim.get(k)
                            break
                    if not _is_url(source):
                        violations.append("%s FACT claim needs a source URL (got %r)" % (where, source))
    return violations


def claim_rows(data):
    """One (claim,label,source) row per claim in a (valid) receipt."""
    rows = []
    claims = data.get("claims") if isinstance(data, dict) else None
    if not isinstance(claims, list):
        return rows
    for claim in claims:
        if not isinstance(claim, dict):
            continue
        text = claim.get("claim")
        rows.append((text if isinstance(text, str) else "" if text is None else str(text),
                     claim.get("label") or "", _claim_source(claim)))
    return rows


def claim_objects(data):
    """One {claim,label,source} object per claim in a (valid) receipt."""
    return [{"claim": c, "label": l, "source": s} for c, l, s in claim_rows(data)]


def render_csv_rows(data):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["claim", "label", "source"])
    for row in claim_rows(data):
        w.writerow(row)
    return buf.getvalue()


def render_jsonl(data):
    """One JSON object per line (claim,label,source) for a valid receipt."""
    return "".join(json.dumps(obj, ensure_ascii=False, sort_keys=True) + "\n" for obj in claim_objects(data))


def _normalize_claim(text):
    if not isinstance(text, str):
        text = "" if text is None else str(text)
    return " ".join(text.casefold().split())


def duplicate_groups(data):
    """Return duplicate groups in first-occurrence order.

    Each group is {"kind": "claim"|"source", "key": normalized value,
    "indices": [claim indices]}. Empty normalized claim texts and
    empty (stripped) sources are ignored.
    """
    if not isinstance(data, dict) or not isinstance(data.get("claims"), list):
        return []
    claims = data["claims"]
    groups = []
    seen = {}
    order = []
    for i, claim in enumerate(claims):
        if not isinstance(claim, dict):
            continue
        for kind, key in (("claim", _normalize_claim(claim.get("claim"))),
                          ("source", _claim_source(claim).strip())):
            if not key:
                continue
            ident = (kind, key)
            if ident not in seen:
                seen[ident] = {"kind": kind, "key": key, "indices": []}
                order.append(ident)
            seen[ident]["indices"].append(i)
    for ident in order:
        group = seen[ident]
        if len(group["indices"]) > 1:
            groups.append(group)
    return groups


def duplicate_lines(data):
    """One line per duplicate group (claim groups before source groups
    only insofar as first occurrence interleaves them by claim order)."""
    lines = []
    for group in duplicate_groups(data):
        where = ", ".join("claims[%d]" % i for i in group["indices"])
        if group["kind"] == "claim":
            lines.append("duplicate claim text: %r (%s) x%d" % (group["key"], where, len(group["indices"])))
        else:
            lines.append("duplicate source URL: %s (%s) x%d" % (group["key"], where, len(group["indices"])))
    return lines


def load_receipt_file(path):
    """Return (violations, claim_count, data). Unreadable/bad is a violation."""
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except OSError as e:
        return ["cannot read %s: %s" % (path, e)], 0, None
    except ValueError as e:
        return ["invalid JSON in %s: %s" % (path, e)], 0, None
    violations = lint_receipt(data)
    count = len(data.get("claims")) if isinstance(data, dict) and isinstance(data.get("claims"), list) else 0
    return violations, count, data


def lint_file(path):
    """Return (violations, claim_count). Unreadable/bad input is a violation."""
    violations, count, _data = load_receipt_file(path)
    return violations, count


def main(argv=None):
    p = argparse.ArgumentParser(description="Offline linter for a hive research receipt JSON file.")
    p.add_argument("file", metavar="FILE", help="receipt JSON, e.g. research/2026-12-15-example.json")
    p.add_argument("--json", action="store_true", help="emit a machine-readable JSON report")
    p.add_argument("--export-rows", action="store_true", help="emit one CSV row per claim (claim,label,source) from a valid receipt; no CSV on violations")
    p.add_argument("--export-jsonl", action="store_true", help="emit one JSON object per claim (claim,label,source) from a valid receipt; no JSONL on violations")
    p.add_argument("--duplicates", action="store_true", help="report duplicate normalized claim texts and duplicate non-empty source URLs, one line per group; exit 2 on violations or any duplicate")
    args = p.parse_args(argv)
    violations, count, data = load_receipt_file(args.file)
    ok = not violations
    groups = duplicate_groups(data) if args.duplicates else []
    lines = duplicate_lines(data) if args.duplicates else []
    dup_ok = ok and not groups
    if args.duplicates and args.json:
        print(json.dumps({"file": args.file, "ok": dup_ok, "claims": count, "violations": violations, "duplicates": lines, "duplicate_groups": groups}, indent=2, sort_keys=True))
        return 0 if dup_ok else 2
    if args.duplicates:
        print(("PASS " if dup_ok else "FAIL ") + args.file)
        print("claims: %d" % count)
        for v in violations:
            print("- " + v)
        for line in lines:
            print(line)
        if not dup_ok:
            print("violations: %d" % len(violations))
            print("duplicate groups: %d" % len(groups))
        return 0 if dup_ok else 2
    if args.export_jsonl and ok:
        sys.stdout.write(render_jsonl(data))
    elif args.export_rows and ok:
        sys.stdout.write(render_csv_rows(data))
    elif args.json:
        print(json.dumps({"file": args.file, "ok": ok, "claims": count, "violations": violations}, indent=2, sort_keys=True))
    else:
        print(("PASS " if ok else "FAIL ") + args.file)
        print("claims: %d" % count)
        for v in violations:
            print("- " + v)
        if not ok:
            print("violations: %d" % len(violations))
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())

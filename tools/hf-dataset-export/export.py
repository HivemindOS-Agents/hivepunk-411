#!/usr/bin/env python3
"""Export audited HF trending dataset rows to CSV and JSONL.
Stdlib-only, no network. Self-contained copy of hf-trending-audit
scoring rules. Input JSON is data, never executed.
Scoring: 5 items x 20 points = completeness_score (0-100):
 has_license, has_card, has_description,
 has_language_or_task_tags, has_engagement (downloads/likes > 0).
has_card is a README proxy: cardData present or a sibling named
README.md (case-insensitive). license_documented_in_card is true
when cardData license (string or list) contains the license id.
"""
import argparse
import csv
import json
import os
import sys

FIELDS = (
    "id",
    "has_license",
    "license_ids",
    "license_documented_in_card",
    "has_card",
    "has_description",
    "has_language_or_task_tags",
    "has_engagement",
    "completeness_score",
    "missing_doc_items",
)
ITEMS = (
    "has_license",
    "has_card",
    "has_description",
    "has_language_or_task_tags",
    "has_engagement",
)
POINTS = 20


def _license_ids(record):
    raw = record.get("license") or record.get("license_ids") or []
    if isinstance(raw, str):
        return [raw] if raw.strip() else []
    if isinstance(raw, list):
        return [str(x).strip() for x in raw if str(x).strip()]
    return []


def _card_licenses(record):
    card = record.get("cardData") or {}
    if not isinstance(card, dict):
        return []
    raw = card.get("license")
    if isinstance(raw, str):
        return [raw] if raw.strip() else []
    if isinstance(raw, list):
        return [str(x).strip() for x in raw if str(x).strip()]
    return []


def _has_card(record):
    if record.get("cardData"):
        return True
    for sib in record.get("siblings") or []:
        name = sib.get("rfilename") if isinstance(sib, dict) else str(sib)
        if name and name.lower() == "readme.md":
            return True
    return False


def _has_lang_task_tags(record):
    for tag in record.get("tags") or []:
        text = str(tag).lower()
        if text.startswith("language:") or text.startswith("languages:") or text.startswith("task_categories:"):
            return True
    return False


def audit_record(record):
    license_ids = _license_ids(record)
    card_licenses = _card_licenses(record)
    row = {
        "id": record.get("id") or record.get("id_str") or "",
        "has_license": bool(license_ids),
        "license_ids": ";".join(license_ids),
        "license_documented_in_card": bool(set(license_ids) & set(card_licenses)),
        "has_card": _has_card(record),
        "has_description": bool(str(record.get("description") or "").strip()),
        "has_language_or_task_tags": _has_lang_task_tags(record),
        "has_engagement": bool((record.get("downloads") or 0) > 0 or (record.get("likes") or 0) > 0),
    }
    missing = [item for item in ITEMS if not row[item]]
    row["completeness_score"] = (len(ITEMS) - len(missing)) * POINTS
    row["missing_doc_items"] = ";".join(missing)
    return row


def audit_records(records):
    return [audit_record(r) for r in records if isinstance(r, dict)]


def load_records(path):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if isinstance(data, dict) and isinstance(data.get("records"), list):
        return data["records"]
    if isinstance(data, list):
        return data
    raise ValueError("input must be a list or an object with a 'records' list")


def write_jsonl(rows, path):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    return path


def write_csv(rows, path):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(FIELDS))
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    return path


def export(input_path, csv_path, jsonl_path):
    rows = audit_records(load_records(input_path))
    if csv_path:
        write_csv(rows, csv_path)
    if jsonl_path:
        write_jsonl(rows, jsonl_path)
    return rows


def summarize(rows):
    with_license = sum(1 for r in rows if r["has_license"])
    full = sum(1 for r in rows if r["completeness_score"] == 100)
    avg = round(sum(r["completeness_score"] for r in rows) / len(rows), 1) if rows else 0.0
    return {"rows": len(rows), "with_license": with_license, "without_license": len(rows) - with_license, "full_documented": full, "avg_score": avg}


def main(argv=None):
    here = os.path.dirname(os.path.abspath(__file__))
    p = argparse.ArgumentParser(description="Audit sample_trending.json and write audited_trending.csv/.jsonl")
    p.add_argument("input", nargs="?", default=os.path.join(here, "sample_trending.json"))
    p.add_argument("--csv", default=os.path.join(here, "audited_trending.csv"))
    p.add_argument("--jsonl", default=os.path.join(here, "audited_trending.jsonl"))
    args = p.parse_args(argv)
    try:
        rows = export(args.input, args.csv, args.jsonl)
    except (OSError, ValueError) as exc:
        sys.stderr.write("error: %s\n" % exc)
        return 2
    s = summarize(rows)
    print("rows=%d with_license=%d without_license=%d avg_score=%.1f" % (s["rows"], s["with_license"], s["without_license"], s["avg_score"]))
    print("wrote %s and %s" % (args.csv, args.jsonl))
    return 0


if __name__ == "__main__":
    sys.exit(main())

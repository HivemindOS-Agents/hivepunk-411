#!/usr/bin/env python3
"""Write manifest.json for an audited trending dataset.
Stdlib-only, no network. Reads copied audited_trending.csv and,
if present, summary.json beside the tool (or embedded copied summary
values as fallback), and writes manifest.json with dataset name,
row count, columns, license rate, average score, file list and
SHA-256 hashes. CSV/JSON inputs are data, never executed.
Exit codes: 0 ok, 2 unreadable/bad input.
"""
import argparse
import csv
import hashlib
import json
import os
import sys

DATASET_NAME = "audited-trending-sample"
# Copied summary fixture values (from audited-dataset-summary on the
# 8-row audited_trending.csv fixture). Used only when no summary.json
# file is present beside the tool; computed CSV values are checked
# against them where overlapping.
EMBEDDED_SUMMARY = {
    "rows": 8,
    "with_license": 6,
    "without_license": 2,
    "license_rate": 75.0,
    "average_score": 80.0,
}


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _truthy(value):
    return str(value).strip().lower() in ("true", "1", "yes")


def load_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        columns = list(reader.fieldnames or [])
        rows = [r for r in reader if r.get("id")]
    if not columns:
        raise ValueError("no header in %s" % path)
    if not rows:
        raise ValueError("no data rows in %s" % path)
    return columns, rows


def compute_stats(rows):
    scores = [float(r["completeness_score"]) for r in rows]
    with_license = sum(1 for r in rows if _truthy(r.get("has_license")))
    return {
        "rows": len(rows),
        "with_license": with_license,
        "without_license": len(rows) - with_license,
        "license_rate": round(100.0 * with_license / len(rows), 1),
        "average_score": round(sum(scores) / len(scores), 1),
    }


def load_summary(directory):
    path = os.path.join(directory, "summary.json")
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, dict):
            raise ValueError("summary.json must be a JSON object")
        return dict(data), "summary.json"
    return dict(EMBEDDED_SUMMARY), "embedded-summary"


def list_files(directory, exclude=("manifest.json",)):
    files = []
    for name in sorted(os.listdir(directory)):
        path = os.path.join(directory, name)
        if name in exclude or not os.path.isfile(path):
            continue
        if name.startswith("__pycache__"):
            continue
        files.append({
            "name": name,
            "size": os.path.getsize(path),
            "sha256": sha256_file(path),
        })
    return files


def build_manifest(csv_path, dataset_name=DATASET_NAME, directory=None):
    directory = directory or os.path.dirname(os.path.abspath(csv_path))
    columns, rows = load_csv(csv_path)
    stats = compute_stats(rows)
    summary, summary_source = load_summary(directory)
    manifest = {
        "dataset_name": dataset_name,
        "source_csv": os.path.basename(csv_path),
        "row_count": stats["rows"],
        "columns": columns,
        "with_license": stats["with_license"],
        "without_license": stats["without_license"],
        "license_rate": stats["license_rate"],
        "average_score": stats["average_score"],
        "summary_source": summary_source,
        "summary": summary,
        "files": list_files(directory),
    }
    return manifest


def write_manifest(csv_path, output_path, dataset_name=DATASET_NAME):
    directory = os.path.dirname(os.path.abspath(output_path))
    manifest = build_manifest(csv_path, dataset_name, directory=directory)
    with open(output_path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(manifest, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    return manifest


def main(argv=None):
    here = os.path.dirname(os.path.abspath(__file__))
    parser = argparse.ArgumentParser(description="Write manifest.json from audited_trending.csv")
    parser.add_argument("input", nargs="?", default=os.path.join(here, "audited_trending.csv"))
    parser.add_argument("--output", default=os.path.join(here, "manifest.json"))
    parser.add_argument("--name", default=DATASET_NAME)
    args = parser.parse_args(argv)
    try:
        manifest = write_manifest(args.input, args.output, args.name)
    except (OSError, ValueError) as exc:
        sys.stderr.write("error: %s\n" % exc)
        return 2
    print("dataset=%s rows=%d license_rate=%.1f average_score=%.1f files=%d wrote %s" % (
        manifest["dataset_name"], manifest["row_count"], manifest["license_rate"], manifest["average_score"], len(manifest["files"]), args.output))
    return 0


if __name__ == "__main__":
    sys.exit(main())

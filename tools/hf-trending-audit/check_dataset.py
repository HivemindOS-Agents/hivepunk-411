#!/usr/bin/env python3
"""Validate a header-first hf-trending-audit JSONL dataset and its manifest.

Usage:
  python3 check_dataset.py DATASET.jsonl MANIFEST.json [--expected-url URL]

Checks, exiting 2 with 'error: ...' on stderr at the first failure:
  - dataset is non-empty UTF-8, first line is a JSON object with type=header
  - header fields is a list including id, downloads, likes, trendingScore
  - header source equals the exact request URL (default: the HF trending API URL)
  - header row_count is present, is an integer, and equals the number of data rows
  - every data row is a JSON object with a non-empty string id and numeric
    (non-bool) downloads, likes and trendingScore
  - ids are unique
  - manifest is a JSON object whose sha256 (keys: sha256, file_sha256 or
    dataset_sha256) equals the SHA-256 of the dataset file bytes exactly
  - manifest carries the exact request URL (keys checked in order:
    request_url, requestUrl, source, url) and it equals the expected URL
  - manifest row_count, if present, is an integer and equals the number of data rows
Stdlib only; no network. Input is data, never executed.
"""
import argparse
import hashlib
import json
import sys

EXPECTED_URL = "https://huggingface.co/api/datasets?sort=trendingScore&direction=-1"
REQUIRED_FIELDS = ("id", "downloads", "likes", "trendingScore")
NUMERIC_FIELDS = ("downloads", "likes", "trendingScore")
SHA_KEYS = ("sha256", "file_sha256", "dataset_sha256")
URL_KEYS = ("request_url", "requestUrl", "source", "url")


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _first_present(obj, keys):
    for key in keys:
        if key in obj and obj[key] is not None:
            return obj[key], key
    return None, None


def _check_row_count(value, actual, where):
    if not _is_int(value):
        raise ValueError("%s row_count must be an integer; got %r" % (where, value))
    if value != actual:
        raise ValueError("%s row_count %r does not match %d data rows" % (where, value, actual))


def validate(dataset_path, manifest_path, expected_url=EXPECTED_URL, dataset_bytes=None, manifest_obj=None):
    """Validate and return a summary dict; raise ValueError on any failure."""
    if dataset_bytes is None:
        try:
            with open(dataset_path, "rb") as fh:
                dataset_bytes = fh.read()
        except OSError as exc:
            raise ValueError("cannot read dataset %r: %s" % (dataset_path, exc))
    if not dataset_bytes.strip():
        raise ValueError("empty dataset file: %s" % dataset_path)
    try:
        text = dataset_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("dataset is not valid UTF-8: %s" % exc)
    lines = [line for line in text.splitlines() if line.strip()]
    try:
        header = json.loads(lines[0])
    except json.JSONDecodeError as exc:
        raise ValueError("first line is not valid JSON: %s" % exc)
    if not isinstance(header, dict) or header.get("type") != "header":
        raise ValueError("first line must be a header object with type=header")
    fields = header.get("fields")
    if not isinstance(fields, list):
        raise ValueError("header fields must be a list")
    missing = [f for f in REQUIRED_FIELDS if f not in fields]
    if missing:
        raise ValueError("header fields missing required field(s): %s" % ", ".join(missing))
    if header.get("source") != expected_url:
        raise ValueError("header source must be the exact request URL %r; got %r" % (expected_url, header.get("source")))
    if "row_count" not in header:
        raise ValueError("header row_count is missing")
    if not _is_int(header["row_count"]):
        raise ValueError("header row_count must be an integer; got %r" % (header["row_count"],))
    rows = []
    seen = set()
    for lineno, line in enumerate(lines[1:], start=2):
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError("line %d is not valid JSON: %s" % (lineno, exc))
        if not isinstance(row, dict):
            raise ValueError("line %d is not a JSON object" % lineno)
        for field in REQUIRED_FIELDS:
            if field not in row or row[field] is None:
                raise ValueError("line %d missing required field %s" % (lineno, field))
        if not isinstance(row["id"], str) or not row["id"].strip():
            raise ValueError("line %d id must be a non-empty string" % lineno)
        for field in NUMERIC_FIELDS:
            if not _is_number(row[field]):
                raise ValueError("line %d field %s must be a number; got %r" % (lineno, field, row[field]))
        if row["id"] in seen:
            raise ValueError("line %d duplicate id %r" % (lineno, row["id"]))
        seen.add(row["id"])
        rows.append(row)
    _check_row_count(header["row_count"], len(rows), "header")
    if manifest_obj is None:
        try:
            with open(manifest_path, encoding="utf-8") as fh:
                manifest_obj = json.load(fh)
        except OSError as exc:
            raise ValueError("cannot read manifest %r: %s" % (manifest_path, exc))
        except json.JSONDecodeError as exc:
            raise ValueError("manifest is not valid JSON: %s" % exc)
    if not isinstance(manifest_obj, dict):
        raise ValueError("manifest must be a JSON object")
    sha_value, sha_key = _first_present(manifest_obj, SHA_KEYS)
    if sha_value is None:
        raise ValueError("manifest is missing a sha256 field (looked for %s)" % ", ".join(SHA_KEYS))
    actual_sha = hashlib.sha256(dataset_bytes).hexdigest()
    if str(sha_value).lower() != actual_sha:
        raise ValueError("manifest %s %r does not match dataset sha256 %s" % (sha_key, sha_value, actual_sha))
    url_value, url_key = _first_present(manifest_obj, URL_KEYS)
    if url_value is None:
        raise ValueError("manifest is missing the exact request URL (looked for %s)" % ", ".join(URL_KEYS))
    if url_value != expected_url:
        raise ValueError("manifest %s must be the exact request URL %r; got %r" % (url_key, expected_url, url_value))
    if "row_count" in manifest_obj:
        _check_row_count(manifest_obj["row_count"], len(rows), "manifest")
    return {"rows": len(rows), "sha256": actual_sha, "source": expected_url, "ids": [r["id"] for r in rows]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", help="header-first JSONL dataset")
    parser.add_argument("manifest", help="manifest JSON for the dataset")
    parser.add_argument("--expected-url", default=EXPECTED_URL, help="exact request URL that header and manifest must carry")
    args = parser.parse_args(argv)
    try:
        summary = validate(args.dataset, args.manifest, expected_url=args.expected_url)
    except ValueError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    print("ok: %d row(s), sha256 %s, source %s" % (summary["rows"], summary["sha256"], summary["source"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())

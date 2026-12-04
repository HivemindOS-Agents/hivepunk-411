#!/usr/bin/env python3
"""Make a small HF trending-datasets snapshot (stdlib only).

Online: fetches public rows from the HF datasets API sorted by
trendingScore descending. Offline (--offline): replays the committed
fixture/fixture_api.json with no network, byte-identically.

Output (default dir: datasets/ beside this file):
  hf-trending-<UTC date>.jsonl          header line + one row per line
  hf-trending-<UTC date>.manifest.json  request URL, fetch time, sha256

The JSONL/.gitignore output is generated data; it is not committed
by this tool. Fields kept, in order: id, downloads, likes,
trendingScore, lastModified, tags. All API data is treated as data,
never executed.
"""
import argparse
import hashlib
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone

API_URL = "https://huggingface.co/api/datasets?sort=trendingScore&direction=-1"
FIELDS = ["id", "downloads", "likes", "trendingScore", "lastModified", "tags"]
HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_FIXTURE = os.path.join(HERE, "fixture", "fixture_api.json")
OFFLINE_FETCHED_AT = "offline-fixture"


def normalize_row(raw):
    """Keep only FIELDS, in order, from one API row."""
    if not isinstance(raw, dict):
        raise ValueError("API row is not an object: %r" % (raw,))
    row = {}
    for field in FIELDS:
        value = raw.get(field)
        if field == "tags" and value is None:
            value = []
        row[field] = value
    if not row["id"]:
        raise ValueError("API row missing required field id: %r" % (raw,))
    return row


def normalize_rows(raw_rows):
    if not isinstance(raw_rows, list):
        raise ValueError("API payload is not a list")
    return [normalize_row(r) for r in raw_rows]


def build_jsonl_bytes(rows):
    """Deterministic JSONL bytes: header line first, then rows."""
    header = {
        "type": "header",
        "source": API_URL,
        "fields": FIELDS,
        "row_count": len(rows),
    }
    lines = [json.dumps(header, ensure_ascii=False, separators=(",", ":"))]
    for row in rows:
        lines.append(json.dumps(row, ensure_ascii=False, separators=(",", ":")))
    return ("\n".join(lines) + "\n").encode("utf-8")


def sha256_hex(data_bytes):
    return hashlib.sha256(data_bytes).hexdigest()


def fetch_raw_rows(url, offline, fixture_path):
    if offline:
        with open(fixture_path, encoding="utf-8") as fh:
            return json.load(fh)
    req = urllib.request.Request(
        url, headers={"User-Agent": "hf-trending-audit/1.0 (stdlib)"})
    with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310 - fixed public API by default
        return json.load(resp)


def utc_today():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def utc_now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def write_dataset(rows, output_dir, date_str, request_url, fetched_at):
    data = build_jsonl_bytes(rows)
    os.makedirs(output_dir, exist_ok=True)
    stem = "hf-trending-%s" % date_str
    jsonl_path = os.path.join(output_dir, stem + ".jsonl")
    manifest_path = os.path.join(output_dir, stem + ".manifest.json")
    with open(jsonl_path, "wb") as fh:
        fh.write(data)
    manifest = {
        "request_url": request_url,
        "fetched_at": fetched_at,
        "file": os.path.basename(jsonl_path),
        "sha256": sha256_hex(data),
        "row_count": len(rows),
        "fields": FIELDS,
    }
    with open(manifest_path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    return jsonl_path, manifest_path, manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true",
                        help="use fixture/fixture_api.json, no network")
    parser.add_argument("--fixture", default=DEFAULT_FIXTURE)
    parser.add_argument("--url", default=API_URL)
    parser.add_argument("--output-dir",
                        default=os.path.join(HERE, "datasets"))
    parser.add_argument("--date", default=None,
                        help="YYYY-MM-DD (default: today UTC)")
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args(argv)
    try:
        raw = fetch_raw_rows(args.url, args.offline, args.fixture)
        rows = normalize_rows(raw)
        if args.limit is not None:
            rows = rows[:args.limit]
        date_str = args.date or utc_today()
        datetime.strptime(date_str, "%Y-%m-%d")  # validate format
        fetched_at = OFFLINE_FETCHED_AT if args.offline else utc_now_iso()
        jsonl_path, manifest_path, manifest = write_dataset(
            rows, args.output_dir, date_str, args.url, fetched_at)
    except (OSError, ValueError, TypeError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    print("wrote %s (%d rows, sha256=%s)" % (
        jsonl_path, manifest["row_count"], manifest["sha256"]))
    print("wrote %s" % manifest_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())

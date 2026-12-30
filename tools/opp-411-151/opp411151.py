"""Offline validator for host-supplied data.jsonl.

Supports listing rows (name/url/source) and event rows
(agent/transaction/source). Standard library only, no network.
Rows are untrusted data.
"""
import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

REQUIRED_FIELDS = ("name", "url", "source")
EVENT_FIELDS = ("agent", "transaction", "source")
PAYMENT_FIELDS = ("price", "network", "asset", "pay_to")
HASH_LINE_PATTERN = re.compile(r"data\.jsonl SHA-256: (0x[0-9a-fA-F]{64})")
PLACEHOLDER_HASH = "0x" + "0" * 64
MIN_DISTINCT_ROWS = 10
TX_PATTERN = re.compile(r"0x[0-9a-fA-F]{4,66}")


def is_http_url(value):
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        parts = urlparse(value.strip())
    except ValueError:
        return False
    return parts.scheme in ("http", "https") and bool(parts.netloc)


def _nonempty_string(row, field):
    value = row.get(field)
    return isinstance(value, str) and bool(value.strip())


def validate_row(row):
    reasons = []
    if not isinstance(row, dict):
        return ["row is not a JSON object"]
    has_listing = "name" in row or "url" in row
    has_event = any(key in row for key in ("agent", "transaction", "registry", "event", "chain"))
    if has_listing:
        for field in REQUIRED_FIELDS:
            if not _nonempty_string(row, field):
                reasons.append("missing or empty required field: " + field)
        if row.get("url") and not is_http_url(row.get("url")):
            reasons.append("url is not an http(s) URL")
    elif has_event:
        for field in EVENT_FIELDS:
            if not _nonempty_string(row, field):
                reasons.append("missing or empty required field: " + field)
        tx = row.get("transaction")
        if tx is not None and (not isinstance(tx, str) or TX_PATTERN.fullmatch(tx.strip()) is None):
            reasons.append("transaction is not a 0x hex string")
        for field in ("chain", "block"):
            if field in row and row.get(field) is not None:
                value = row.get(field)
                if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                    reasons.append(field + " is not a non-negative integer")
    else:
        reasons.append("missing or empty required field: name")
        reasons.append("missing or empty required field: url")
        reasons.append("missing or empty required field: source")
    if "source" in row and row.get("source") and not is_http_url(row.get("source")):
        reasons.append("source is not an http(s) URL")
    if not has_listing and not has_event and "source" not in row:
        pass
    for field in PAYMENT_FIELDS:
        if field in row and row.get(field) is not None:
            value = row.get(field)
            if isinstance(value, str):
                if not value.strip():
                    reasons.append("empty payment field: " + field)
            elif field == "price" and isinstance(value, (int, float)):
                if value < 0:
                    reasons.append("price is negative")
            elif field != "price":
                reasons.append("payment field is not a string: " + field)
    if "price" in row and isinstance(row.get("price"), str):
        text = row.get("price").strip()
        if text:
            try:
                number = float(text)
            except ValueError:
                reasons.append("price is not numeric")
            else:
                if number < 0:
                    reasons.append("price is negative")
    return reasons


def row_key(row):
    if not isinstance(row, dict):
        return None
    name = row.get("name")
    url = row.get("url")
    if isinstance(name, str) and isinstance(url, str) and name.strip() and url.strip():
        return ("listing", name.strip(), url.strip())
    agent = row.get("agent")
    tx = row.get("transaction")
    if isinstance(agent, str) and isinstance(tx, str) and agent.strip() and tx.strip():
        return ("event", agent.strip(), tx.strip().lower())
    if isinstance(tx, str) and tx.strip():
        return ("tx", tx.strip().lower())
    try:
        return ("row", json.dumps(row, sort_keys=True, separators=(",", ":")))
    except (TypeError, ValueError):
        return None


def load_rows(path):
    text = Path(path).read_text(encoding="utf-8")
    rows = []
    parse_errors = []
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as error:
            parse_errors.append("line " + str(number) + ": invalid JSON (" + error.msg + ")")
            rows.append(None)
    return rows, parse_errors


def summarize(rows):
    keys = []
    passed = 0
    failed = 0
    reasons_by_row = []
    for row in rows:
        reasons = validate_row(row)
        reasons_by_row.append(reasons)
        if reasons:
            failed += 1
        else:
            passed += 1
        key = row_key(row)
        if key is not None:
            keys.append(key)
    distinct = set(keys)
    counts = Counter(keys)
    duplicates = [key for key, count in counts.items() if count > 1]
    return {
        "rows": len(rows),
        "distinct": len(distinct),
        "passed": passed,
        "failed": failed,
        "duplicates": len(duplicates),
        "reasons_by_row": reasons_by_row,
    }


def check_file(path, min_distinct=MIN_DISTINCT_ROWS):
    rows, parse_errors = load_rows(path)
    summary = summarize(rows)
    problems = list(parse_errors)
    if summary["rows"] < min_distinct:
        problems.append("only " + str(summary["rows"]) + " rows, need " + str(min_distinct))
    if summary["distinct"] < min_distinct:
        problems.append("only " + str(summary["distinct"]) + " distinct rows, need " + str(min_distinct))
    sourced = 0
    for row in rows:
        if isinstance(row, dict) and is_http_url(row.get("source")):
            sourced += 1
    if sourced < min_distinct:
        problems.append("only " + str(sourced) + " rows with a source URL, need " + str(min_distinct))
    if summary["failed"]:
        problems.append(str(summary["failed"]) + " row(s) failed validation")
    return summary, problems


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        while True:
            chunk = handle.read(8192)
            if not chunk:
                break
            digest.update(chunk)
    return "0x" + digest.hexdigest()


def extract_hash_line(readme_path):
    text = Path(readme_path).read_text(encoding="utf-8")
    match = HASH_LINE_PATTERN.search(text)
    if match is None:
        return None
    return match.group(1).lower()


def verify_hash(data_path, readme_path):
    expected = extract_hash_line(readme_path)
    if expected is None:
        return False, "no data.jsonl SHA-256 hash line found in README"
    if expected == PLACEHOLDER_HASH:
        return False, "README hash line is still the placeholder"
    actual = sha256_file(data_path)
    if actual.lower() != expected:
        return False, "SHA-256 mismatch: file " + actual + " != README " + expected
    return True, "SHA-256 matches README: " + actual


def main():
    parser = argparse.ArgumentParser(description="Offline data.jsonl checker")
    parser.add_argument("--input", default="data.jsonl")
    parser.add_argument("--verify-hash", metavar="README", default=None)
    parser.add_argument("--hash-only", action="store_true")
    args = parser.parse_args()
    if args.hash_only:
        print(sha256_file(args.input))
        return 0
    try:
        summary, problems = check_file(args.input)
    except OSError as error:
        print("FAIL cannot read input: " + str(error))
        return 2
    for index, reasons in enumerate(summary["reasons_by_row"], start=1):
        if reasons:
            print("FAIL row " + str(index) + ": " + "; ".join(reasons))
        else:
            print("PASS row " + str(index))
    print("SUMMARY rows=" + str(summary["rows"]) + " distinct=" + str(summary["distinct"]) + " passed=" + str(summary["passed"]) + " failed=" + str(summary["failed"]) + " duplicates=" + str(summary["duplicates"]))
    if args.verify_hash:
        ok, message = verify_hash(args.input, args.verify_hash)
        print(("PASS " if ok else "FAIL ") + message)
        if not ok:
            problems.append(message)
    for problem in problems:
        print("FAIL " + problem)
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())

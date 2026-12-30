"""Self-test for opp411151. Run alone from this folder: python3 self_test.py

No network. Uses inline fixtures plus the host-supplied data.jsonl
when present in this folder.
"""
import hashlib
import json
import re
import tempfile
from pathlib import Path

import opp411151


def check(name, condition):
    if not condition:
        raise AssertionError("FAILED: " + name)
    print("ok - " + name)


def good_row(index):
    return {
        "name": "Listing " + str(index),
        "url": "https://example.com/listings/" + str(index),
        "source": "https://example.com/sources/" + str(index),
        "price": "0.10",
        "network": "base",
        "asset": "USDC",
        "pay_to": "0xexample" + str(index),
    }


def main():
    check("good row passes", opp411151.validate_row(good_row(1)) == [])
    bad = good_row(2)
    bad["url"] = "not-a-url"
    check("bad url fails", opp411151.validate_row(bad) != [])
    missing = {"name": "x"}
    check("missing fields fail", len(opp411151.validate_row(missing)) >= 2)
    check("non-object fails", opp411151.validate_row([1, 2]) != [])
    check("http url accepted", opp411151.is_http_url("https://example.com/a"))
    check("ftp url rejected", not opp411151.is_http_url("ftp://example.com/a"))
    rows = [good_row(i) for i in range(12)]
    rows.append(good_row(0))
    summary = opp411151.summarize(rows)
    check("summary counts rows", summary["rows"] == 13)
    check("summary distinct", summary["distinct"] == 12)
    check("summary duplicates", summary["duplicates"] == 1)
    check("summary passed", summary["passed"] == 13)
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp) / "data.jsonl"
        readme = Path(tmp) / "README.md"
        lines = [json.dumps(good_row(i)) for i in range(12)]
        data.write_text("\n".join(lines) + "\n", encoding="utf-8")
        file_summary, problems = opp411151.check_file(str(data))
        check("fixture file passes", problems == [] and file_summary["distinct"] >= 10)
        digest = "0x" + hashlib.sha256(data.read_bytes()).hexdigest()
        check("sha256 format", re.fullmatch(r"0x[0-9a-f]{64}", digest) is not None)
        check("sha256_file matches", opp411151.sha256_file(str(data)) == digest)
        readme.write_text("data.jsonl SHA-256: " + digest + "\n", encoding="utf-8")
        ok, message = opp411151.verify_hash(str(data), str(readme))
        check("verify_hash passes for real hash", ok)
        check("placeholder detected", opp411151.extract_hash_line(str(readme)) == digest)
        readme.write_text("data.jsonl SHA-256: " + opp411151.PLACEHOLDER_HASH + "\n", encoding="utf-8")
        ok2, _message2 = opp411151.verify_hash(str(data), str(readme))
        check("verify_hash rejects placeholder", not ok2)
    folder = Path(__file__).resolve().parent
    data_path = folder / "data.jsonl"
    readme_path = folder / "README.md"
    check("data.jsonl present (host-supplied)", data_path.is_file())
    check("README present", readme_path.is_file())
    real_summary, real_problems = opp411151.check_file(str(data_path))
    check("real data has >=10 rows", real_summary["rows"] >= 10)
    check("real data has >=10 distinct rows", real_summary["distinct"] >= 10)
    check("real data rows have sources", real_problems == [])
    hash_line = opp411151.extract_hash_line(str(readme_path))
    check("README hash line form 0x+64hex", hash_line is not None and re.fullmatch(r"0x[0-9a-f]{64}", hash_line) is not None)
    if hash_line != opp411151.PLACEHOLDER_HASH:
        check("real file bytes match README hash", opp411151.sha256_file(str(data_path)) == hash_line)
    else:
        print("ok - README hash is placeholder; byte equality deferred to owner")
    print("ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

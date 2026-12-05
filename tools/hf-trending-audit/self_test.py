#!/usr/bin/env python3
"""Self-test for check_dataset.py. No args, no network.
Run alone in this folder: python3 self_test.py
Valid fixture passes; tampered hash, duplicate id, row_count
mismatch, wrong URL and missing required field all exit 2.
"""
import hashlib
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check_dataset as tool

FAILS = []
FIXTURE = os.path.join(HERE, "fixture.jsonl")


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def _manifest_for(data, **overrides):
    manifest = {
        "source": tool.EXPECTED_URL,
        "sha256": hashlib.sha256(data).hexdigest(),
        "row_count": sum(1 for line in data.decode("utf-8").splitlines() if line.strip()) - 1,
    }
    manifest.update(overrides)
    return manifest


def _write(path, data, manifest):
    with open(path, "wb") as fh:
        fh.write(data)
    mpath = path + ".manifest.json"
    with open(mpath, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh)
    return mpath


def _fixture_data(tmp):
    if os.path.exists(FIXTURE):
        with open(FIXTURE, "rb") as fh:
            return fh.read()
    rows = [
        {"type": "header", "source": tool.EXPECTED_URL, "fields": ["id", "downloads", "likes", "trendingScore", "lastModified", "tags"], "row_count": 2},
        {"id": "fixture-org/example-alpha", "downloads": 15230, "likes": 412, "trendingScore": 91.5, "lastModified": "2026-12-03T10:00:00.000Z", "tags": []},
        {"id": "fixture-org/example-beta", "downloads": 9810, "likes": 260, "trendingScore": 57.25, "lastModified": "2026-12-02T08:30:00.000Z", "tags": []},
    ]
    return ("\n".join(json.dumps(r) for r in rows) + "\n").encode("utf-8")


def _set_row_count(data, value):
    # Fixture serialises compactly ("row_count":4); built-in uses spaced
    # ("row_count": 2). Replace whichever form is present.
    out = data
    for old in (b'"row_count": 4', b'"row_count":4', b'"row_count": 2', b'"row_count":2'):
        out = out.replace(old, ('"row_count":%d' % value).encode("utf-8"))
    return out


def main():
    with tempfile.TemporaryDirectory() as tmp:
        data = _fixture_data(tmp)
        good = os.path.join(tmp, "data.jsonl")
        good_manifest = _write(good, data, _manifest_for(data))
        summary = tool.validate(good, good_manifest)
        check("valid fixture row count", summary["rows"] == 4 if os.path.exists(FIXTURE) else summary["rows"] == 2)
        check("valid fixture sha256", summary["sha256"] == hashlib.sha256(data).hexdigest())
        check("valid fixture CLI exits 0", tool.main([good, good_manifest]) == 0)
        # Tampered hash: manifest sha for other bytes.
        bad = os.path.join(tmp, "tampered.jsonl")
        bad_manifest = _write(bad, data, _manifest_for(data, sha256="0" * 64))
        check("tampered hash exits 2", tool.main([bad, bad_manifest]) == 2)
        try:
            tool.validate(bad, bad_manifest)
            check("tampered hash raises", False)
        except ValueError as exc:
            check("tampered hash raises", "sha256" in str(exc))
        # Duplicate id with a correct hash for the duplicated data.
        lines = data.decode("utf-8").strip().splitlines()
        dup_header = json.loads(lines[0])
        dup_header["row_count"] = len(lines)
        dup_data = (json.dumps(dup_header) + "\n" + "\n".join(lines[1:]) + "\n" + lines[1] + "\n").encode("utf-8")
        dup = os.path.join(tmp, "dup.jsonl")
        dup_manifest = _write(dup, dup_data, _manifest_for(dup_data))
        check("duplicate id exits 2", tool.main([dup, dup_manifest]) == 2)
        # Wrong exact URL.
        wrong = os.path.join(tmp, "wrongurl.jsonl")
        wrong_manifest = _write(wrong, data, _manifest_for(data, source="https://example.com/other"))
        check("wrong request URL exits 2", tool.main([wrong, wrong_manifest]) == 2)
        # Row_count mismatch in header (hash recomputed so only row_count is wrong).
        rc_data = _set_row_count(data, 99)
        check("row_count fixture actually changed", rc_data != data)
        rc = os.path.join(tmp, "rc.jsonl")
        rc_manifest = _write(rc, rc_data, _manifest_for(rc_data))
        check("row_count mismatch exits 2", tool.main([rc, rc_manifest]) == 2)
        try:
            tool.validate(rc, rc_manifest)
            check("row_count mismatch raises", False)
        except ValueError as exc:
            check("row_count mismatch raises", "row_count" in str(exc))
        # Row_count mismatch only in manifest (correct hash and URL).
        mr = os.path.join(tmp, "manifest_rc.jsonl")
        mr_manifest = _write(mr, data, _manifest_for(data, row_count=99))
        check("manifest row_count mismatch exits 2", tool.main([mr, mr_manifest]) == 2)
        # Missing required field in a row (hash recomputed).
        rows = [json.loads(line) for line in data.decode("utf-8").strip().splitlines()]
        del rows[1]["likes"]
        miss_data = ("\n".join(json.dumps(r) for r in rows) + "\n").encode("utf-8")
        miss = os.path.join(tmp, "miss.jsonl")
        miss_manifest = _write(miss, miss_data, _manifest_for(miss_data))
        check("missing required field exits 2", tool.main([miss, miss_manifest]) == 2)
        check("missing file exits 2", tool.main([good, os.path.join(tmp, "nope.json")]) == 2)
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())

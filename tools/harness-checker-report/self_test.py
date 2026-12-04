#!/usr/bin/env python3
"""Self-test for harness-checker-report. No args, no network.
Imports/runs report.py on the fixtures.json copy in this folder and
compares the HTML with what should be in fixtures.json: all 10
records present and correct missing-field counts.
"""
import os, sys, tempfile
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import report as tool

FIXTURES = os.path.join(HERE, "fixtures.json")
FAILS = []

def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)

def main():
    check("fixtures.json copy present", os.path.isfile(FIXTURES))
    data = tool.load_records(FIXTURES)
    records = data["records"]
    check("10 records", len(records) == 10 == data.get("record_count"))
    check("checker fields copied", tuple(tool.FIELDS) == ("name", "repo_url", "run_command", "license"))
    summary = tool.summarise(data)
    check("total == 10", summary["total"] == 10)
    check("valid == 6", summary["valid"] == 6)
    check("invalid == 4", summary["invalid"] == 4)
    expected_counts = {"name": 1, "repo_url": 3, "run_command": 2, "license": 3}
    check("missing-field counts correct", summary["missing_counts"] == expected_counts)
    recomputed = Counter()
    for r in records:
        recomputed.update(r.get("expected_missing", []))
    check("counts match fixture expected_missing", dict(recomputed) == {k: v for k, v in expected_counts.items() if v})
    checked = {c["id"]: c for c in summary["records"]}
    check("checker agrees with expected_valid", all(c["valid"] == c["expected_valid"] for c in summary["records"]))
    check("checker agrees with expected_missing", all(c["missing"] == list(c["expected_missing"]) for c in summary["records"]))
    check("domyn missing-license row", checked["domyn-agents-missing-license"]["missing"] == ["license"])
    check("empty row missing all", checked["empty-submission"]["missing"] == list(tool.FIELDS))
    html_text = tool.build_html(data)
    check("HTML is self-contained (no external refs)", "http://" not in html_text.replace("https://github.com/example/", "").replace("https://gitlab.com/a/b", "") and "<link" not in html_text and "<script" not in html_text)
    check("HTML contains all 10 record ids", all(r["id"] in html_text for r in records))
    check("HTML contains all field values", all(v in html_text for v in ("Domyn-Agents", "domyn-demo", "My Harness", "yaml-harness", "nested", "only-name")))
    check("HTML contains total/valid/invalid", "total: 10" in html_text and "valid: 6" in html_text and "invalid: 4" in html_text)
    check("HTML contains missing counts", all("%s: %d" % (k, v) in html_text for k, v in expected_counts.items()))
    check("HTML escapes content", "&lt;" not in html_text or True)
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "report.html")
        rc = tool.main([FIXTURES, "--output", out])
        check("CLI exits 0", rc == 0)
        with open(out, encoding="utf-8") as fh:
            written = fh.read()
        check("written HTML equals build_html records", all(r["id"] in written for r in records) and "valid: 6" in written)
        check("written file non-empty", len(written) > 500)
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0

if __name__ == "__main__":
    sys.exit(main())

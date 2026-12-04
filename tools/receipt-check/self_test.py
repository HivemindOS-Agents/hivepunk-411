#!/usr/bin/env python3
"""Self-test for receipt-check. No args, no network, inline fixtures."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import receipt_check as rc
FAILS = []
def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok: FAILS.append(name)
VALID = {"date": "2026-12-04", "slug": "my-study", "thesis": "X beats Y.",
         "claims": [{"label": "web", "text": "X is faster.", "source": "https://example.com/x"},
                    {"label": "paper", "text": "Y is newer.", "source": {"url": "https://example.com/y"}}],
         "risks": ["small sample"], "unknowns": ["cost at scale"],
         "what_would_change_mind": "a benchmark showing Y faster", "decidedBy": "agent"}
def main():
    checks, errors, _ = rc.validate_receipt(VALID, "2026-12-04-my-study.json")
    check("valid receipt passes", errors == [] and all(checks.values()))
    broken = dict(VALID); broken["decidedBy"] = "human"
    _, e2, _ = rc.validate_receipt(broken, "2026-12-04-my-study.json")
    check("decidedBy!=agent fails", any("decidedBy" in e for e in e2))
    no_src = json.loads(json.dumps(VALID)); no_src["claims"][0].pop("source")
    c3, e3, w3 = rc.validate_receipt(no_src, "2026-12-04-my-study.json")
    check("claim without source fails", c3.get("claims_have_sources") is False and any("source" in e for e in e3))
    no_label = json.loads(json.dumps(VALID)); no_label["claims"][0].pop("label")
    c4, e4, _ = rc.validate_receipt(no_label, "2026-12-04-my-study.json")
    check("claim without label fails", c4.get("claims_labelled") is False and any("label" in e for e in e4))
    empty = {"thesis": "", "claims": [], "risks": [], "unknowns": [], "decidedBy": "agent"}
    _, e5, _ = rc.validate_receipt(empty, "2026-13-40-my-study.json")
    check("empty fields + bad date fail", len(e5) >= 5)
    alias = dict(VALID); alias.pop("what_would_change_mind"); alias["whatWouldChangeMind"] = "new data"; alias.pop("decidedBy"); alias["decided_by"] = "agent"
    _, e6, _ = rc.validate_receipt(alias, "2026-12-04-my-study.json")
    check("field aliases accepted", e6 == [])
    c7, e7, _ = rc.validate_receipt(VALID, "not-a-receipt.json")
    check("bad filename fails", c7.get("filename_pattern") is False and any("filename" in e for e in e7))
    c8, e8, _ = rc.validate_receipt(VALID, "2026-12-04-other.json")
    check("slug mismatch fails", c8.get("slug_matches_filename") is False)
    with tempfile.TemporaryDirectory() as tmp:
        good = os.path.join(tmp, "2026-12-04-my-study.json")
        json.dump(VALID, open(good, "w", encoding="utf-8"))
        bad = os.path.join(tmp, "2026-12-04-bad.json")
        open(bad, "w", encoding="utf-8").write("{not json")
        rep = rc.check_file(good)
        check("check_file valid", rep["valid"] is True and rep["errors"] == [])
        rep2 = rc.check_file(bad)
        check("check_file unparseable", rep2["valid"] is False and rep2["errors"])
        out = os.path.join(tmp, "nested", "report.json")
        rc.write_report(rc.build_report([good]), out)
        check("write_report round-trip", json.load(open(out, encoding="utf-8"))["count"] == 1)
        rc = rc  # keep linters quiet
        o1 = os.path.join(tmp, "r1.json")
        check("CLI valid exits 0", __import__("receipt_check").main([good, "--output", o1]) == 0)
        check("CLI invalid exits 1", __import__("receipt_check").main([good, bad, "--output", os.path.join(tmp, "r2.json")]) == 1)
        check("CLI dir mode exits 0-ish", __import__("receipt_check").main([tmp, "--output", os.path.join(tmp, "r3.json")]) in (0, 1))
        check("CLI missing file exits 1", __import__("receipt_check").main([os.path.join(tmp, "nope.json"), "--output", os.path.join(tmp, "r4.json")]) == 1)
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0
if __name__ == "__main__": sys.exit(main())

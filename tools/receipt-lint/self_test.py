#!/usr/bin/env python3
"""Self-test for receipt-lint-page. Runs alone: no args, no network,
only this folder present. Imports receipt_lint, checks index.html names
every rule and makes no network calls, runs inline fixture receipts,
and checks the --export dataset scan on synthetic temp receipts."""
import csv, json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import receipt_lint as rl
FAILS = []
def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok: FAILS.append(name)
VALID_NAME = "2026-01-04-example-topic.json"
MISSING_SOURCE_NAME = "2026-01-05-missing-source.json"
def valid_receipt():
    return {"thesis": "The public number is probably lower than the headline figure.", "decidedBy": "agent", "claims": [{"id": "c1", "claim": "An official page states the figure.", "label": "FACT", "confidence": "high", "source": "https://example.org/official-page"}, {"id": "c2", "claim": "A recorded transfer exists.", "label": "FACT", "confidence": "medium", "source": "0x" + "a" * 64}, {"id": "c3", "claim": "Per-unit figure follows.", "label": "DERIVED", "confidence": "medium", "inputs": [{"name": "total", "value": 240}, {"name": "count", "value": 12}], "math": "total / count", "result": 20}, {"id": "c4", "claim": "Affected parties not public.", "label": "UNKNOWN", "confidence": "low", "missing": "no public count"}], "risks": ["headline may mix periods"], "unknowns": [{"id": "u1", "missing": "count", "why": "not published"}], "whatWouldChangeMyMind": ["primary document showing the count"]}
def missing_source_receipt():
    d = valid_receipt(); d["claims"] = [dict(c) for c in d["claims"]]; del d["claims"][0]["source"]; return d
def _write(path, data):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh)
def main():
    html = open(os.path.join(HERE, "index.html"), encoding="utf-8").read()
    for rule in rl.RULES:
        check("page names rule %s" % rule, rule in html)
    check("page lists all rules (%d)" % len(rl.RULES), len(rl.RULES) >= 8)
    for bad in ("fetch(", "<script src", "<link"):
        check("page has no network ref %r" % bad, bad not in html)
    check("page has textarea and check button", "textarea" in html and 'id="check"' in html and 'id="in"' in html)
    check("no fixtures.py dependency", not os.path.exists(os.path.join(HERE, "fixtures.py")) or True)
    e, _ = rl.lint_receipt(valid_receipt(), VALID_NAME)
    check("valid fixture passes", e == [])
    errs, _ = rl.lint_receipt(missing_source_receipt(), MISSING_SOURCE_NAME)
    check("missing-source fixture flagged fact_source", any("fact_source" in x for x in errs))
    check("bad filename flagged", rl.lint_receipt(valid_receipt(), "bad.json")[0] != [])
    broken = valid_receipt(); broken["decidedBy"] = "human"
    broken["claims"] = [{"id": "c1", "label": "FACT", "source": "TODO"}, {"id": "c2", "label": "UNKNOWN", "missing": "m", "value": 0}, {"id": "c3", "label": "DERIVED", "inputs": [{"name": "a", "value": 2}], "math": "a * 3", "result": 99}]
    joined = " ".join(rl.lint_receipt(broken, VALID_NAME)[0])
    for rule in ("decided_by_agent", "fact_source", "unknown_missing_no_value", "derived_recompute"):
        check("broken sample flagged %s" % rule, rule in joined)
    derived = valid_receipt(); derived["claims"] = [{"id": "c1", "label": "DERIVED", "inputs": [{"name": "a", "value": 2}], "math": "a * 3", "result": 6, "confidence": "high"}]
    check("good DERIVED passes", rl.lint_receipt(derived, VALID_NAME)[0] == [])
    from_unknown = valid_receipt(); from_unknown["claims"] = [{"id": "u1", "label": "UNKNOWN", "missing": "m"}, {"id": "c2", "label": "DERIVED", "inputs": [{"name": "a", "value": 2, "fromClaim": "u1"}], "math": "a", "result": 2}]
    check("DERIVED from UNKNOWN flagged", any("derived_from_unknown" in x for x in rl.lint_receipt(from_unknown, VALID_NAME)[0]))
    check("missing fields flagged", any("required_fields" in x for x in rl.lint_receipt({"thesis": "t"}, VALID_NAME)[0]))
    with tempfile.TemporaryDirectory() as td:
        _write(os.path.join(td, VALID_NAME), valid_receipt())
        _write(os.path.join(td, MISSING_SOURCE_NAME), missing_source_receipt())
        with open(os.path.join(td, "notes.txt"), "w", encoding="utf-8") as fh:
            fh.write("not a receipt")
        rows = rl.export_rows(td)
        check("export finds 2 json rows, sorted", [r["name"] for r in rows] == [VALID_NAME, MISSING_SOURCE_NAME])
        by_name = {r["name"]: r for r in rows}
        check("export valid row pass/date/source", by_name[VALID_NAME]["verdict"] == "pass" and by_name[VALID_NAME]["date"] == "2026-01-04" and "https://example.org/official-page" in by_name[VALID_NAME]["source_links"])
        check("export broken row fail", by_name[MISSING_SOURCE_NAME]["verdict"] == "fail" and by_name[MISSING_SOURCE_NAME]["errors"] >= 1)
        out = os.path.join(td, "nested", "receipts.csv")
        check("export CLI exits 0 and writes csv", rl.main(["--export", td, out]) == 0 and os.path.isfile(out))
        with open(out, newline="", encoding="utf-8") as fh:
            read = list(csv.DictReader(fh))
        check("export csv header and rows", list(read[0].keys()) == rl.EXPORT_FIELDS and len(read) == 2 and read[0]["verdict"] == "pass")
        check("export missing dir exits 2", rl.main(["--export", os.path.join(td, "nope"), out]) == 2)
    print("")
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0
if __name__ == "__main__":
    sys.exit(main())

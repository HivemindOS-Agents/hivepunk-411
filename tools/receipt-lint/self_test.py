#!/usr/bin/env python3
"""Self-test for receipt-lint-page. Runs alone: no args, no network,
only this folder present. Imports receipt_lint, checks index.html names
every rule and makes no network calls, runs inline fixture receipts."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import receipt_lint as rl
FAILS = []
def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok: FAILS.append(name)
# Inline fixtures (previously a separate fixtures.py; inlined so the
# test cannot fail in an isolated folder where that file is absent).
VALID_NAME = "2026-01-04-example-topic.json"
MISSING_SOURCE_NAME = "2026-01-05-missing-source.json"
def valid_receipt():
    return {"thesis": "The public number is probably lower than the headline figure.", "decidedBy": "agent", "claims": [{"id": "c1", "claim": "An official page states the figure.", "label": "FACT", "confidence": "high", "source": "https://example.org/official-page"}, {"id": "c2", "claim": "A recorded transfer exists.", "label": "FACT", "confidence": "medium", "source": "0x" + "a" * 64}, {"id": "c3", "claim": "Per-unit figure follows.", "label": "DERIVED", "confidence": "medium", "inputs": [{"name": "total", "value": 240}, {"name": "count", "value": 12}], "math": "total / count", "result": 20}, {"id": "c4", "claim": "Affected parties not public.", "label": "UNKNOWN", "confidence": "low", "missing": "no public count"}], "risks": ["headline may mix periods"], "unknowns": [{"id": "u1", "missing": "count", "why": "not published"}], "whatWouldChangeMyMind": ["primary document showing the count"]}
def missing_source_receipt():
    d = valid_receipt(); d["claims"] = [dict(c) for c in d["claims"]]; del d["claims"][0]["source"]; return d
def main():
    html = open(os.path.join(HERE, "index.html"), encoding="utf-8").read()
    for rule in rl.RULES:
        check("page names rule %s" % rule, rule in html)
    check("page lists all rules (%d)" % len(rl.RULES), len(rl.RULES) >= 8)
    for bad in ("fetch(", "<script src", "<link"):
        check("page has no network ref %r" % bad, bad not in html)
    # URL schemes appear only inside the source-validation regexes, never as fetched URLs.
    check("page has textarea and check button", "textarea" in html and 'id="check"' in html and 'id="in"' in html)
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
    print("")
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0
if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Self-test for receipt-lint-page. Runs alone: no args, no network.
Checks: page names every rule in copied receipt_lint.py; page makes no
network calls; sample receipts pass/fail as expected via lint_receipt.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import receipt_lint as rl  # noqa: E402

FAILS = []


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def base(**over):
    d = {"thesis": "t", "risks": ["r"], "unknowns": [],
         "whatWouldChangeMyMind": ["w"], "decidedBy": "agent",
         "claims": [{"id": "c1", "claim": "x", "label": "FACT", "confidence": "high",
                     "source": "https://example.org/doc"}]}
    d.update(over)
    return d


def main():
    html = open(os.path.join(HERE, "index.html"), encoding="utf-8").read()
    for rule in rl.RULES:
        check("page names rule %s" % rule, rule in html)
    check("page lists all rules (%d)" % len(rl.RULES), len(rl.RULES) >= 8)
    for bad in ("fetch(", "<script src", "<link", "http://", "https://"):
        check("page has no network ref %r" % bad, bad not in html)
    check("page has textarea and check button", id_check(html))

    e, w = rl.lint_receipt(base(), "2026-01-04-example.json")
    check("valid sample passes", e == [])
    check("valid sample filename ok", rl.lint_receipt(base(), "bad.json")[0] != [])

    broken = base(decidedBy="human", claims=[{"id": "c1", "label": "FACT", "source": "TODO"},
                                             {"id": "c2", "label": "UNKNOWN", "missing": "m", "value": 0},
                                             {"id": "c3", "label": "DERIVED", "inputs": [{"name": "a", "value": 2}], "math": "a * 3", "result": 99}])
    errs, _ = rl.lint_receipt(broken, "2026-01-04-example.json")
    joined = " ".join(errs)
    for rule in ("decided_by_agent", "fact_source", "unknown_missing_no_value", "derived_recompute"):
        check("broken sample flagged %s" % rule, rule in joined)

    derived = base(claims=[{"id": "c1", "label": "DERIVED", "inputs": [{"name": "a", "value": 2}], "math": "a * 3", "result": 6, "confidence": "high"}])
    check("good DERIVED passes", rl.lint_receipt(derived, "2026-01-04-example.json")[0] == [])
    from_unknown = base(claims=[{"id": "u1", "label": "UNKNOWN", "missing": "m"},
                                {"id": "c2", "label": "DERIVED", "inputs": [{"name": "a", "value": 2, "fromClaim": "u1"}], "math": "a", "result": 2}])
    check("DERIVED from UNKNOWN flagged", any("derived_from_unknown" in x for x in rl.lint_receipt(from_unknown, "2026-01-04-example.json")[0]))
    check("missing fields flagged", any("required_fields" in x for x in rl.lint_receipt({"thesis": "t"}, "2026-01-04-example.json")[0]))
    print("")
    if FAILS:
        print("SELF-TEST FAILED (%d)" % len(FAILS))
        return 1
    print("SELF-TEST PASSED")
    return 0


def id_check(html):
    return "textarea" in html and 'id="check"' in html and 'id="in"' in html


if __name__ == "__main__":
    sys.exit(main())

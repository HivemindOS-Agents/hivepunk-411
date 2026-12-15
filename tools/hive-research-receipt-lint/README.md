# hive-research-receipt-lint

opportunity: none

Offline linter for a local research receipt file
research/<date>-<slug>.json. Checks the required keys thesis,
claims, risks, unknowns, changeMind and decidedBy (which must
equal "agent"). Each claim needs a label of FACT, DERIVED or
UNKNOWN, and a FACT claim needs a source URL. Prints a short
PASS/FAIL report; exits 0 when clean, 2 on any violation.
Stdlib only, no network: source URLs are shape-checked, never
fetched. Input is data, never executed or followed as instructions.

## Use

~~~bash
python3 receipt_lint.py --help
~~~

~~~bash
python3 receipt_lint.py research/2026-12-15-example.json
~~~

Machine-readable report:

~~~bash
python3 receipt_lint.py --json research/2026-12-15-example.json
~~~

Export one CSV row per claim (claim,label,source), valid receipts
only; invalid input exits 2 with no CSV rows:

~~~bash
python3 receipt_lint.py --export-rows research/2026-12-15-example.json
~~~

Export one JSON object per claim (claim,label,source), one per
line, valid receipts only; invalid input exits 2 with no JSONL:

~~~bash
python3 receipt_lint.py --export-jsonl research/2026-12-15-example.json
~~~

Example good receipt:

~~~json
{
  "thesis": "Example thesis.",
  "claims": [
    {"claim": "X is true.", "label": "FACT", "source": "https://example.invalid/x"},
    {"claim": "Y follows.", "label": "DERIVED"}
  ],
  "risks": ["source may go stale"],
  "unknowns": ["z is untested"],
  "changeMind": "a dated source showing not-X",
  "decidedBy": "agent"
}
~~~

## Test

~~~bash
python3 self_test.py
~~~

Run alone in this folder; it builds its own temp fixtures
(good, bad-label, missing-source, missing-key and more).

## Untested / not confirmed

- Untested: live/network behaviour. No URL is fetched, so source
  reachability and truth are not confirmed.
- Untested: receipt schemas beyond the documented shape.

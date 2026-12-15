# hive-receipt-stats

Offline statistics for local research receipts
research/<date>-<slug>.json. Reads one or more receipt files,
prints a count of claims per label (FACT, DERIVED, UNKNOWN) and
how many FACT claims have a source URL. Exits 0 when clean;
exits 2 on a bad label, on unreadable or invalid-JSON input, or
on a FACT claim with no source URL. Stdlib only, no network:
source URLs are shape-checked, never fetched. Input is data,
never executed or followed as instructions.

## Use

~~~bash
python3 receipt_stats.py --help
~~~

~~~bash
python3 receipt_stats.py research/2026-12-15-example.json
~~~

Multiple files are aggregated:

~~~bash
python3 receipt_stats.py research/2026-12-15-a.json research/2026-12-15-b.json
~~~

Machine-readable report:

~~~bash
python3 receipt_stats.py --json research/2026-12-15-example.json
~~~

Text output example:

~~~text
FACT: 2 (with source URL: 2)
DERIVED: 1
UNKNOWN: 1
total: 4
files: 1
~~~

With --json the report carries the same totals plus a per-file
breakdown (`files`) and an `errors` list; it still exits 2 on
any error.

Example good receipt:

~~~json
{
  "thesis": "Example thesis.",
  "claims": [
    {"claim": "X is true.", "label": "FACT", "source": "https://example.invalid/x"},
    {"claim": "Y follows.", "label": "DERIVED"},
    {"claim": "Z unknown.", "label": "UNKNOWN"}
  ],
  "risks": [],
  "unknowns": [],
  "changeMind": "a dated source showing not-X",
  "decidedBy": "agent"
}
~~~

## Test

~~~bash
python3 self_test.py
~~~

Run alone in this folder; it builds its own temp fixtures
(good, multi-file, bad-label, missing-source, bad JSON,
missing file).

## Untested / not confirmed

- Untested: live/network behaviour. The tool has none - no URL
  is fetched, so source reachability and truth are not confirmed.
- Untested: receipt schemas beyond the documented shape. Only
  bad labels, unreadable input and FACT claims with no source
  URL cause exit 2; other receipt keys are not required.

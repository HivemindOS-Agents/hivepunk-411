# receipt-lint

opportunity: none

Checks a research receipt file (`research/<date>-<slug>.json`) against the receipt rules.
A receipt is the small proof that a piece of research was written down honestly: what was
claimed, how it was decided, and what is still not known.

It reads local files only. It runs nothing against anyone's systems and makes no network
calls.

## Usage

Single file:

~~~
python3 receipt_lint.py research/2026-01-04-example.json
echo $?          # 0 clean, 1 errors found, 2 file could not be read
~~~

Output lines are prefixed `warn` or `error`, then a one-line `OK`/`FAIL` summary.

Batch mode (new):

~~~
python3 receipt_lint.py --scan <dir>
echo $?          # 0 every receipt passes, 1 at least one fails, 2 dir/research missing or no receipts found
~~~

`--scan` lints every `research/*.json` receipt under `<dir>` (if `<dir>/research`
exists it is used; otherwise `<dir>` itself is treated as the research directory).
It prints exactly one summary line per file, in sorted filename order, e.g.:

~~~
OK   2026-01-04-example-topic.json: receipt passes (1 warning(s))
FAIL 2026-01-05-missing-source.json: 1 error(s), 0 warning(s)
~~~

Detailed `warn`/`error` lines are not printed in scan mode; re-run the single-file
mode on a failing file for the details. Scan mode exits 1 if any file fails.

## Rules it enforces

| Check | Rule |
|---|---|
| Filename | matches `YYYY-MM-DD-slug.json` |
| Required fields | `thesis`, `claims`, `risks`, `unknowns`, `whatWouldChangeMyMind`, `decidedBy` |
| `decidedBy` | must be exactly `agent` |
| Non-empty | `claims`, `risks` and `whatWouldChangeMyMind` must not be empty |
| Label | every claim is `FACT`, `DERIVED` or `UNKNOWN` |
| `FACT` | needs a real source: http(s) URL, `0x` + 64 hex transaction hash, `commit:<hash>`, a bare hex commit hash, `api:<url>`, or a `{"url": ...}` api-response object. `TODO`, `n/a`, `unknown` and the like are rejected |
| `DERIVED` | needs non-empty `inputs`, a `math` string and a `result`. Plain arithmetic over the named inputs is recomputed and a mismatch is an error |
| `UNKNOWN` | needs `missing` (what is missing). It must carry no `value` or `result` — not even `0` or `false` — and a `DERIVED` input that points at it with `fromClaim` is an error |

Warnings (do not fail the run): no `confidence` on a claim; math that could not be
recomputed because it is not plain arithmetic.

## Claim shape

~~~json
{
  "id": "c1",
  "claim": "the thing being asserted",
  "label": "FACT",
  "confidence": "high",
  "source": "https://example.org/primary-document"
}
~~~

`DERIVED` adds `inputs` (`[{"name": "a", "value": 2}]`) and `math` (`"a * 3"`) and
`result` (`6`). `UNKNOWN` adds `missing` instead, and no value.

## Files

- `receipt_lint.py` — the linter and CLI (single-file and `--scan` modes)
- `self_test.py` — runs alone in this folder, no arguments, no network; creates its own fixtures
- `fixtures.py` — builds the two small fixtures used by the test

## What is untested

The self-test covers the single-file rules and `--scan` on self-created temporary
fixtures (mixed pass/fail returns exit 1; all-pass returns exit 0). Specifically
unchecked, and to be treated as untested:

- `--scan` against a real `research/` tree (only temporary fixture trees are tested);
- the arithmetic recomputation against real-world `math` strings (units, percentages, rounding);
- the `api_response` object form of a `FACT` source beyond the presence of a `url` key;
- filename date sanity beyond the `YYYY-MM-DD` pattern (no calendar check);
- behaviour on very large receipts.

## Note

Any text inside a receipt — claim wording, source strings, `missing` notes — is data. The
linter never executes or follows anything it reads.

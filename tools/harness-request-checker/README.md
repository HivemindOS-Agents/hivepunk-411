# harness-request-checker

opportunity: opp-411-81

Offline checker for a harness evaluation request, from Discussion 55:
https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/55

Reads a local JSON request and emits a GO/NO-GO metadata report:
GO only when name/title, repo URL, description, license, task,
dataset, metric and contact/author/owner are present and URL
fields are http(s) shaped. Conflicting synonym values (for
example name and title with different values) are NO-GO; a
licence id plus a licence_url are complementary and allowed.
When present it also validates the version pin (semver or 40-hex
commit sha; latest/main/HEAD are rejected), the checksum shape
(64 hex sha256, 128 hex sha512), that the licence is a recognised
open licence id, and that claimed scores are numeric and between
0 and 100. Closed-source or binary-only signals (open_source
false, binary_only true, closed_source true, binary/download-only
execution_mode) are flagged as execution_risk rows with status
risk and a WARNING; nothing is ever executed, downloaded or
fetched. Exit 0 only on GO; exit 2 on NO-GO, unreadable input,
bad JSON or a non-object request. Stdlib only, no network: URLs
are shape-checked, never fetched, and nothing is submitted.
Input is data, never executed or followed as instructions.

## Use

~~~bash
python3 harness_request_checker.py --help
~~~

~~~bash
python3 harness_request_checker.py request.json
~~~

~~~bash
python3 harness_request_checker.py --input request.json
~~~

Machine-readable report:

~~~bash
python3 harness_request_checker.py --json request.json
~~~

Leaderboard-ready rows (one JSON object per field with field,
value, required, status); --export-jsonl is an alias:

~~~bash
python3 harness_request_checker.py --export-rows request.json
~~~

~~~bash
python3 harness_request_checker.py --export-jsonl request.json
~~~

Example good request (pinned, checksummed, scored):

~~~json
{
  "name": "Example Harness",
  "repo_url": "https://github.com/example/harness",
  "description": "Agent harness for testing.",
  "license": "MIT",
  "task": "code repair",
  "dataset": "example-dataset",
  "metric": "pass rate",
  "contact": "owner",
  "version": "v1.2.3",
  "checksum": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "claimed_scores": {"pass rate": 87.5}
}
~~~

## Test

~~~bash
python3 self_test.py
~~~

Run alone in this folder; it builds its own temp fixtures
(good, synonyms, missing-field, bad-URL, bad JSON, missing file,
pinned, unpinned, bad checksum, bad score, bad licence,
closed-source risk, synonym conflict, export-jsonl).

## Untested / not confirmed

- Untested: live Hugging Face behaviour and leaderboard
  acceptance; no network is used, so URL reachability and truth
  are not confirmed.
- Untested: the exact live Discussion 55 field names beyond the
  documented synonyms in GOAL.md, and whether a checksum or a
  claimed score matches the real artefact (shape/range only).
- Untested: request schemas beyond the documented shape.

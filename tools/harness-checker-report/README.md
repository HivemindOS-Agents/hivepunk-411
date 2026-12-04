# harness-checker-report

opportunity: opp-411-31
ask: https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/26

Stdlib-only, self-contained HTML summary report built from a copy of `fixtures.json`, reusing the harness checker rules copied into `report.py` (fields `name`, `repo_url`, `run_command`, `license`; aliases and nested `submission`; missing = absent/empty).

## Files

- `report.py` - loads `fixtures.json`, checks each record with the copied checker rules, and writes a single self-contained HTML file (inline CSS, no scripts/links) with totals, valid/invalid counts, per-field missing counts, and a per-record table.
- `fixtures.json` - copy of the 10-record fixtures dataset (`id`, `source_format`, nested `submission`, `expected_missing`, `expected_valid`, `notes`).
- `self_test.py` - imports/runs `report.py` on the copied fixtures and checks the HTML contains all 10 records and the correct missing-field counts (name 1, repo_url 3, run_command 2, license 3; valid 6, invalid 4).
- `README.md` - this file, including the artifacts/test-command log below.

## Usage

~~~bash
cd tools/harness-checker-report
python3 report.py fixtures.json --output report.html
python3 self_test.py
~~~

`report.py` defaults: input `fixtures.json` beside it, output `report.html` beside it. Exit 0 ok, 2 unreadable/invalid input. No network.

## Artifacts / test command log

Exact test command: `cd tools/harness-checker-report && python3 self_test.py`

This step could not run that command in its build environment, so no pass is claimed here. Complete output is written by the host runner to SELFTEST_OUTPUT.md in this folder; copy it from there. (ARTIFACTS log is kept in this README because only four files can be committed in one step: report.py, fixtures.json, self_test.py, README.md.)

## What is untested

Not run in the build environment for this step. Only the 10 fixture shapes are covered; real leaderboard submissions were not checked, and the placeholder Domyn-Agents repo URL/license were not confirmed against a real repository.

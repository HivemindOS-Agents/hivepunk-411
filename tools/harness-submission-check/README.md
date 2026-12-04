# harness-submission-check

opportunity: opp-411-31
ask: https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/26

Stdlib-only, no-network checker for a harness submission folder. It scans `README.md`, `submission.json`, and `submission.yaml`/`submission.yml` for the four leaderboard fields — `name`, `repo_url`, `run_command`, `license` — and writes a JSON missing-fields report. Exit 1 if any field is missing, 0 if all are present, 2 on a bad folder or write error. Submission text is data, never executed.

## Files

- `check_harness.py` - checker (`scan_folder`, `check_folder`, `write_report`, `main`).
- `self_test.py` - run-alone, offline self-test with inline fixtures, including a Domyn-Agents-style headless submission fixture (see below).
- `README.md` - this file.
- `ARTIFACTS.md` - test command log.

## Domyn-Agents-style headless fixture

Covered inline in `self_test.py` (JSON and README variants):

- name: `Domyn-Agents`
- repo_url: `https://github.com/example/domyn-agents` (example placeholder, not a confirmed real upstream URL)
- run_command: `python3 -m domyn_agents --headless`
- license: `MIT`

The self-test asserts both variants are reported valid with all four fields present.

## Detection

Field aliases are accepted (e.g. `harness_name`, `repo`, `run`, `spdx`). In a README, labelled lines (`Name:`, `Repo:`, `Run:`, `License:`), the first `#` heading, the first GitHub/GitLab/Bitbucket URL, the first plausible command in a fenced code block, and an SPDX identifier (MIT, Apache-2.0, BSD-3-Clause, etc.) count. JSON/YAML use the alias keys at top level or under `submission`/`harness`/`entry`/`metadata`. The YAML reader is a minimal flat `key: value` parser (stdlib has no YAML).

## Usage

~~~bash
python3 check_harness.py path/to/submission --output harness_report.json
python3 check_harness.py --dir path/to/submission --output harness_report.json
python3 self_test.py
~~~

Report shape: `{"tool": "harness-submission-check", "path": ..., "fields": {"name": {"present", "value", "source"}, "repo_url": ..., "run_command": ..., "license": ...}, "missing": [...], "missing_fields": [...], "valid": bool, "checked_at": ...}`.

## What is untested

No real leaderboard submission folder was checked from this build environment, so actual field names, README markup conventions, YAML nesting, and license spellings of real submissions are untested and may need alias tuning. The real Domyn-Agents repository URL and license were not confirmed here; the fixture uses example values. No run was performed in this step; the host runner's SELFTEST_OUTPUT.md is the test evidence.

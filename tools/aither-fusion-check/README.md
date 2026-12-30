# aither-fusion-check

opportunity: opp-411-63

Offline, stdlib-only checker for aither-fusion submission JSON rows. No network, no external system; file contents are data, never instructions.

Required canonical fields (synonyms accepted, per GOAL.md): `name` (title), `repo_url` (repo/url/github) as an http(s) URL, `description`, `license`, `task` (task_type), `dataset` (dataset_url), `metric` (evaluation_metric), `contact` (author/owner). If `tiers` is present it must be a non-empty list. A file holds one object, a list, or `{"submissions": [...]}`. Duplicate ids (row `id` if present, else canonical name) are reported across all files given.

## Use

~~~bash
python3 checker.py --help
~~~

~~~bash
python3 checker.py sub1.json sub2.json
~~~

~~~bash
python3 checker.py sub1.json --json
~~~

Exit 0 when clean; exit 2 on issues, bad JSON or an unreadable file.

The companion `aither_fusion_check.py` in this folder is the earlier single-file variant and is unchanged by this step.

## Test

~~~bash
python3 self_test.py
~~~

Run alone in this folder; it builds temp fixtures and imports this folder's checker.py.

Host history: the earlier checker version passed the host self-test (state passed, ran 2026-12-17 04:19 UTC, run https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/49974662116, tail ending SELF-TEST PASSED). checker.py and self_test.py were then updated to the GOAL schema above; no pass is claimed for the updated version until a new logged host run shows SELF-TEST PASSED. SELFTEST_OUTPUT.md is written by the host from a real run; this step did not run the test and did not write that file.

## Untested / not confirmed

- The real required format of Discussion 49 is unconfirmed; fields/synonyms follow GOAL.md and may need aligning if a real format is supplied.
- URL checking is shape only; reachability is never checked.
- Very large files are read whole into memory; behaviour there is untested.
- Extra keys beyond the assumed fields are ignored, not validated.
- This step itself did not execute self_test.py; any pass claim rests only on a logged host run.

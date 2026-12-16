# Goal - aither-fusion-check (opp-411-63)

## Checkable goal
Offline, stdlib-only checker for an aither-fusion harness submission
(ask: https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/49).
Reads a local JSON file (FILE or --input) and reports missing or
malformed required fields. Required: name, repo_url (http(s) URL),
description, license, task, dataset, metric, contact. Synonyms
accepted: title, repo/url/github, task_type, dataset_url,
evaluation_metric, author/owner. If tiers is present it must be a
non-empty list. Exit 0 only on GO; exit 2 on NO-GO, bad JSON,
unreadable file or non-object. Never fetches URLs or executes anything.

## Tasks
- [x] aither_fusion_check.py with --help, --json, --input
- [x] README.md
- [x] self_test.py with temp fixtures
- [ ] Host run of python3 self_test.py; no pass claimed here

## Untested / not confirmed
- The live required format of Discussion 49 is not confirmed; fields are assumed.
- URL reachability is not checked (shape only).
- self_test.py was not run by this step.

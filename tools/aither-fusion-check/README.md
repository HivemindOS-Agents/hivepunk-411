# aither-fusion-check

opportunity: opp-411-63. Offline checker for an aither-fusion submission,
for https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/49

Reports missing or malformed required fields: name, repo_url, description,
license, task, dataset, metric, contact. Exit 0 on GO, 2 on NO-GO or bad
input. Stdlib only; no network; nothing is fetched or executed.

## Use

~~~bash
python3 aither_fusion_check.py --help
~~~

~~~bash
python3 aither_fusion_check.py submission.json
~~~

~~~bash
python3 aither_fusion_check.py --json submission.json
~~~

## Test

~~~bash
python3 self_test.py
~~~

## Untested / not confirmed

- Untested: the live required format of Discussion 49; the field list is assumed.
- Untested: URL reachability (shape only).
- self_test.py was not run by the author of this step; see SELFTEST_OUTPUT.md.

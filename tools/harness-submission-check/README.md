# harness-submission-builder

opportunity: opp-411-35
ask: https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/29

Copies a local agent repo's metadata (name, URL, entry command, version, license) into one submission JSON in the format the leaderboard expects.

## Files

- builder.py - stdlib-only builder. Source: a local repo directory (first of metadata.json, agent.json, submission.json, repo.json, harness.json found in it) or a metadata JSON file. Copies via aliases: name, repo_url, run_command, entry_command, version, license; nested submission/harness/entry/metadata mappings are recognised.
- sample_repo.json - copied sample repo metadata fixture (placeholder URL, not a confirmed live repository).
- self_test.py - imports/runs builder.py on the fixture copy and compares the written submission JSON with the expected one; also checks aliases and missing-field failure.
- README.md - this file, including the artifacts/test-command log below.

## Output format

One flat JSON object: name, repo_url, run_command, plus entry_command, version and license when present in the source. name, repo_url and run_command are required; missing any exits 2 and writes nothing.

## Usage

~~~bash
cd tools/harness-submission-builder
python3 builder.py /path/to/local/agent-repo --output submission.json
python3 builder.py sample_repo.json --output submission.json
python3 self_test.py
~~~

Defaults: source sample_repo.json beside the tool, output submission.json beside it. Exit 0 ok, 2 unreadable/invalid input or missing required fields. No network.

## Artifacts / test command log

Exact test command: `cd tools/harness-submission-builder && python3 self_test.py`

This step could not run that command in its build environment, so no pass is claimed here. Complete output is written by the host runner to SELFTEST_OUTPUT.md in this folder; copy it from there. (ARTIFACTS log is kept in this README because only four files can be committed in one step: builder.py, sample_repo.json, self_test.py, README.md.)

## What is untested

Not run in the build environment for this step. The exact leaderboard schema was not confirmed against a live submission (only the field names from the ask and earlier fixtures), real local repos were not tried, and the sample fixture URL/version/license are placeholders.

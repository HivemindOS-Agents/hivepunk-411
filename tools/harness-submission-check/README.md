# harness-submission-fixtures

Documented JSON fixture dataset of valid/missing-field harness submissions for `tools/harness-submission-check`, plus a stdlib-only exporter to JSONL and CSV.

## Files

- `fixtures.json` - sample dataset copied into this folder: metadata plus 10 records (`id`, `source_format`, nested `submission` with `name`/`repo_url`/`run_command`/`license`, `expected_missing`, `expected_valid`, `notes`).
- `export.py` - converts `fixtures.json` to JSONL and/or CSV. Flattens each record to `id, source_format, name, repo_url, run_command, license, expected_missing, expected_valid, notes`. In CSV, `expected_missing` is `;`-joined and `expected_valid` is `true`/`false`.
- `self_test.py` - imports and runs `export.py` (functions and CLI) on the copied `fixtures.json` and compares exported JSONL/CSV counts, headers, schema and values with the source records.
- `README.md` - this file.

## Usage

~~~bash
cd tools/harness-submission-fixtures
python3 export.py fixtures.json --jsonl fixtures.jsonl --csv fixtures.csv
python3 self_test.py
~~~

Exit codes for `export.py`: 0 ok, 2 unreadable/invalid input or no output requested. No network, no arguments needed for the self-test.

## Test command log (ARTIFACTS note)

Exact command for the host runner: `cd tools/harness-submission-fixtures && python3 self_test.py`
Complete output is written by the host runner to SELFTEST_OUTPUT.md in this folder; it is not reproduced here and no pass is claimed from this build environment.

## What is untested

Not run in the build environment for this step, so no pass is claimed here; the host runner's SELFTEST_OUTPUT.md is the evidence. Real leaderboard submissions and the real Domyn-Agents repo URL/license were not confirmed (placeholder `https://github.com/example/domyn-agents`, MIT) and are not covered beyond these fixture shapes.

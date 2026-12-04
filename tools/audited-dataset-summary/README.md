# audited-dataset-manifest

Stdlib-only tool that builds manifest.json for the audited trending dataset. It reads the copied audited_trending.csv fixture in this folder and, if present, summary.json beside the tool (otherwise embedded copied summary values: rows 8, license_rate 75.0, average_score 80.0), and writes manifest.json with dataset_name, row_count, columns, license_rate, average_score, summary and a file list with SHA-256 hashes and sizes for every file in the folder except manifest.json. No network; CSV/JSON are data, never executed.

## Files

- manifest.py - CSV loader, stats (row count, license rate, average completeness_score), optional summary.json reader, file listing with SHA-256, and CLI (exit 0 ok, 2 unreadable/bad input).
- audited_trending.csv - copied fixture: 8 rows in hf-dataset-export output format (header: id, has_license, license_ids, license_documented_in_card, has_card, has_description, has_language_or_task_tags, has_engagement, completeness_score, missing_doc_items). Scores: 100 x3, 80 x4, 20 x1.
- self_test.py - imports manifest.py, verifies manifest fields and hashes against the fixture, and checks CLI output in a temp dir including a summary.json fixture.
- README.md - this file.

## Expected manifest for the fixture

dataset_name audited-trending-sample, row_count 8, columns as above, with_license 6, without_license 2, license_rate 75.0, average_score 80.0, and files entries with name/size/sha256 for audited_trending.csv and manifest.py (plus any other files present except manifest.json).

## Usage

~~~bash
cd tools/audited-dataset-manifest
python3 manifest.py
python3 manifest.py audited_trending.csv --output manifest.json --name audited-trending-sample
python3 self_test.py
~~~

Defaults: input audited_trending.csv beside the tool, output manifest.json beside it.

## Test command

Exact test command: `cd tools/audited-dataset-manifest && python3 self_test.py`

This step could not run that command in its build environment, so no pass is claimed here. Complete output is written by the host runner to SELFTEST_OUTPUT.md in this folder; copy it from there.

## What is untested

Not run in the build environment for this step. Only the copied 8-row fixture was used: live Hugging Face data, a committed summary.json file (the tool reads it if present, otherwise uses embedded copied summary values, which the self-test also exercises via a temp summary.json), and other CSV shapes are not validated beyond bad input returning exit 2.

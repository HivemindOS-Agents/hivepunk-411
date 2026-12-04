# audited-dataset-summary

opportunity: opp-411-35
ask: https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/29

Stdlib-only tool summarizing the audited trending-dataset CSV produced by hf-dataset-export. It reads a copied audited_trending.csv fixture in this folder and writes summary.md with row count, license rate, average completeness_score, score bands, and missing_doc_items counts. No network; CSV is data, never executed.

## Files

- summary.py - CSV loader, summary computation, Markdown renderer, and CLI (exit 0 ok, 2 unreadable/bad input).
- audited_trending.csv - copied fixture: 8 rows in hf-dataset-export output format (header: id, has_license, license_ids, license_documented_in_card, has_card, has_description, has_language_or_task_tags, has_engagement, completeness_score, missing_doc_items). Scores: 100 x3, 80 x4, 20 x1.
- self_test.py - imports summary.py, verifies counts/averages/bands/missing counts against the fixture, and checks CLI output in a temp dir.
- README.md - this file.

## Expected summary for the fixture

Rows 8, with license 6, license rate 75.0%, average completeness_score 80.0. Bands: 0-19:0, 20-39:1, 40-59:0, 60-79:0, 80-99:4, 100:3. Missing doc items: has_license:2, has_card:2, has_description:1, has_language_or_task_tags:2, has_engagement:1 (only example/no-engagement lacks engagement; example/sparse has downloads=10, so it has engagement).

## Usage

~~~bash
cd tools/audited-dataset-summary
python3 summary.py
python3 summary.py audited_trending.csv --output summary.md
python3 self_test.py
~~~

Defaults: input audited_trending.csv beside the tool, output summary.md beside it.

## Test command

Exact test command: `cd tools/audited-dataset-summary && python3 self_test.py`

This step could not run that command in its build environment, so no pass is claimed here. Complete output is written by the host runner to SELFTEST_OUTPUT.md in this folder; copy it from there.

## What is untested

Not run in the build environment for this step. Only the copied 8-row fixture was used: live Hugging Face trending data, actual README/license text, and SPDX validity are not checked, and other CSV shapes (missing columns, non-numeric scores) are handled only as bad input (exit 2), not validated row by row.

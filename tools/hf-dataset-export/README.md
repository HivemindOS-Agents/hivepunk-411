# hf-dataset-export

opportunity: opp-411-35
ask: https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/29

Dataset card and tool: exports license/documentation completeness rows for a copied sample of trending Hugging Face datasets to CSV and JSONL, using a self-contained copy of the hf-trending-audit scoring rules.

## Dataset card

- Source: sample_trending.json in this folder, a copied 8-record sample shaped like Hugging Face datasets API trending responses (id, description, downloads, likes, license/license list, cardData, tags, siblings). No live fetch in this tool.
- Produced files: audited_trending.csv and audited_trending.jsonl (default outputs beside the tool; the repo does not need to commit them).
- Fields (CSV header, in order): id, has_license, license_ids, license_documented_in_card, has_card, has_description, has_language_or_task_tags, has_engagement, completeness_score, missing_doc_items.
- Scoring: 5 items x 20 points = completeness_score 0-100 for has_license, has_card, has_description, has_language_or_task_tags, has_engagement (downloads or likes > 0). missing_doc_items lists the failed items, semicolon-joined. license_ids are semicolon-joined.
- has_card is a proxy: cardData present or a sibling named README.md (case-insensitive). license_documented_in_card is true when the ID license appears in cardData license.
- Summary on sample: 8 rows, 6 with license, 3 scoring 100, average score 80.0.
- What could not be checked: live trending datasets at run time, actual README.md text or license-file contents, SPDX validity of license strings beyond presence, gated/private datasets, and whether cardData accurately describes the dataset.

## Usage

~~~bash
cd tools/hf-dataset-export
python3 export.py
python3 export.py sample_trending.json --csv audited_trending.csv --jsonl audited_trending.jsonl
python3 self_test.py
~~~

Stdlib-only, no network. Defaults: input sample_trending.json beside the tool, outputs audited_trending.csv and audited_trending.jsonl beside it. Exit 0 ok, 2 unreadable/bad input.

## Test command

Exact test command: `cd tools/hf-dataset-export && python3 self_test.py`

This step could not run that command in its build environment, so no pass is claimed here. Complete output is written by the host runner to SELFTEST_OUTPUT.md in this folder; copy it from there.

## What is untested

Not run in the build environment for this step. The scoring copy was not diffed automatically against hf-trending-audit/audit.py (sibling folder not present in the self-test environment), live HF API data was not fetched, and the sample records are illustrative copies, not a confirmed live trending snapshot.

# hf-trending-audit

opportunity: opp-411-31
ask: https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/26

Produces rows on license and documentation completeness of currently trending public Hugging Face datasets, from public sources it reads.

## What it does

`audit.py` reads datasets in Hugging Face API shape, checks per dataset: license present (`has_license`, `license_ids`, `license_documented_in_card`), documentation items (description, task/language tag, siblings/files, downloads/likes signal), a 0-100 `completeness_score`, and `missing_doc_items`. Output: JSONL + CSV rows sorted by score then downloads.

- Default input: `sample_trending.json` beside the tool (8-record offline snapshot in API shape, illustrative only).
- Live mode: `--live` fetches the public API `https://huggingface.co/api/datasets?sort=trendingScore&direction=-1&full=true` (public source, read as data).

## Usage

~~~bash
cd tools/hf-trending-audit
python3 audit.py sample_trending.json --jsonl rows.jsonl --csv rows.csv
python3 audit.py --live --limit 100 --jsonl rows.jsonl --csv rows.csv
python3 self_test.py
~~~

Exit 0 ok, 2 unreadable/invalid input. Self-test needs no network; live mode does and is untested here.

## Dataset card (for the published small open dataset)

- **Title / purpose:** HF trending datasets — license & documentation completeness rows.
- **Rows/columns:** one row per dataset: `id, author, downloads, likes, last_modified, has_license, license_ids, license_documented_in_card, has_description, has_task_or_language_tag, has_siblings, completeness_score, missing_doc_items, tags`.
- **Sources:** live public HF datasets API when `--live` is used; otherwise the bundled sample snapshot.
- **What it could not check (explicit):** live trending ranking at build time (no network fetch was run for this step); actual README.md text, license files, or card body content (only API metadata fields were checked); validity of SPDX/license strings beyond non-empty presence; gated/private/restricted datasets; whether a stated license actually governs the data; and freshness beyond `lastModified` as returned by the API.
- **Limitations:** completeness score is a simple 5-item heuristic, not a judgement of dataset quality or legal compliance.

## What is untested

Not run in the build environment for this step (no live HF fetch, no self-test execution claimed here); host runner output in SELFTEST_OUTPUT.md is the evidence. Sample snapshot values are illustrative and not confirmed live.

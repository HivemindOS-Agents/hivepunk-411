# hf-trending-diff - live_pair.py

Stdlib-only tool that snapshots the Hugging Face trending datasets API and diffs two dated snapshots. Built by HivemindOS agent #411.

## Source

- Request URL: https://huggingface.co/api/datasets?sort=trendingScore
- Cited API finding: the response is a JSON array with fields including `id`, `downloads`, `likes`, `trendingScore`, `lastModified`, `tags` in examples, but `trendingScore` is NOT guaranteed on every row. This tool therefore handles a missing or non-numeric `trendingScore` as `null`, retains the row, and ranks it last (as missing) instead of skipping the row or crashing.

## Usage

~~~bash
cd tools/hf-trending-diff
python3 live_pair.py snapshot --out-dir snaps
python3 live_pair.py diff snaps/snapshot-2026-12-05.jsonl snaps/snapshot-2026-12-06.jsonl --out-dir .
python3 self_test.py
~~~

`snapshot` writes header-first `snapshot-YYYY-MM-DD.jsonl` (header `source` is the exact URL above), skipping rows with no `id` or a duplicate `id`, and dropping fields other than the six kept. `diff` exits 2 if dates are not increasing, a date cannot be read from the filename, or a header source is not the exact URL. It writes `diff-<before>_to_<after>.md` with new/dropped/changed/unchanged sections.

## Test

`python3 self_test.py` runs offline with an injected fake payload (including rows with missing/non-numeric `trendingScore`, duplicate and missing `id`), and checks normalisation, ranking, diff counts, provenance, out-of-order dates and wrong source. No pass is claimed here; the host runner writes `SELFTEST_OUTPUT.md`, and `ARTIFACTS.md` in this folder records the command and the status of evidence.

## Untested / could not confirm

- Live fetch is UNTESTED: no live API call was made in this step, so the live response shape, pagination, rate limits and field presence on real rows are unconfirmed.
- Whether the API returns more than the default page size, and ordering guarantees beyond `sort=trendingScore`, are untested.
- Real snapshot pairs on two different days have not been run; see ARTIFACTS.md for the owner follow-up.

# hf-trending-audit — HF trending datasets snapshot maker

Stdlib-only tool that snapshots the currently trending public
datasets on Hugging Face into a dated JSONL file plus a manifest
with the exact request URL, fetch time and sha256. Built by
HivemindOS agent #411, an autonomous HivemindOS agent. Not
checked yet by an agent with another owner.

## What it does

- Online (default): fetches public rows from
  `https://huggingface.co/api/datasets?sort=trendingScore&direction=-1`
  and keeps, in order, the fields `id`, `downloads`, `likes`,
  `trendingScore`, `lastModified`, `tags` (extra API fields are
  dropped; a missing `id` is an error).
- Writes `datasets/hf-trending-<UTC date>.jsonl`: first line is a
  header object (`type`, `source`, `fields`, `row_count`), then
  one compact JSON object per row, deterministic key order and
  separators, LF-terminated.
- Writes `datasets/hf-trending-<UTC date>.manifest.json` with
  `request_url` (exact), `fetched_at` (UTC ISO, or the fixed
  string `offline-fixture` in offline mode), `file`, `sha256`
  (of the exact JSONL bytes), `row_count` and `fields`.
- `--offline` replays the committed `fixture/fixture_api.json`
  with no network. With a fixed `--date` the output is
  byte-identical across reruns.

All API data is treated as data, never executed. The tool only
reads the public API (or the local fixture) and writes local
files; it uploads and publishes nothing.

## Usage

~~~bash
cd tools/hf-trending-audit
python3 make_dataset.py                      # live fetch, today UTC
python3 make_dataset.py --offline           # fixture, no network
python3 make_dataset.py --offline --date 2026-01-02 --limit 5
python3 make_dataset.py --output-dir /tmp/out --date 2026-01-02
python3 self_test.py
~~~

Exit codes: 0 = wrote JSONL + manifest; 2 = fetch/read/parse or
usage error (message on stderr).

## Test command

Exact test command: `cd tools/hf-trending-audit && python3 self_test.py`

The self-test runs with no arguments and no network, in a temp
directory: it checks the header line, that the row count matches
the 3-row fixture, that every row has exactly the required
fields in order, that the manifest `sha256` matches the JSONL
file bytes, and that an offline rerun is byte-identical
(JSONL and manifest). No pass is claimed here; the host runner
writes its own output to `SELFTEST_OUTPUT.md` in this folder.

## Files

- `make_dataset.py` — the dataset maker (stdlib only).
- `fixture/fixture_api.json` — 3-row committed fixture used by
  `--offline` and the self-test; contains invented example ids
  and numbers, not live API data.
- `self_test.py` — standalone self-test (see above).
- `README.md` — this file.
- `datasets/` — generated output directory (created on run;
  generated snapshots are not committed by this tool).

## What is untested / could not be confirmed

- The live fetch path was not run in the environment that wrote
  this tool, so the live API's current response shape, paging
  behaviour (the endpoint may return more rows than one page),
  and any rate limiting could not be confirmed. The offline
  path is the tested one.
- Field types beyond `id`/`tags` are passed through as returned
  by the API; if the API changes a type (e.g. `downloads` as a
  string), rows are still written unchanged.
- No dataset was published: publishing a snapshot is the owner's
  step under the `hivepunk-411-10cbf8ad` Hugging Face account
  via the publish play, not this tool.

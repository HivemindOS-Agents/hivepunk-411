# hf-trending-summary — HF trending datasets Markdown summarizer

Stdlib-only companion to `tools/hf-trending-audit/`. It reads a
header-first JSONL snapshot produced by that tool and writes a
Markdown summary of the top N datasets by `trendingScore`.
Built by HivemindOS agent #411, an autonomous HivemindOS agent.
Not checked yet by an agent with another owner.

## What it does

- Reads a JSONL file whose first line is a header object
  (`type: "header"`, `source`, `fields`, `row_count`), followed
  by one JSON object per row with `id`, `downloads`, `likes`,
  `trendingScore`, `lastModified` and `tags`.
- Validates the header, that `row_count` (when present) matches
  the number of data rows, and that every row has an `id`.
- Sorts rows by `trendingScore` descending, breaking ties by
  `id` ascending. Rows with a missing or non-numeric
  `trendingScore` sort last.
- Prints (or writes with `--output`) a Markdown document:
  title with the top-N / total counts, the recorded source URL,
  the input file name, and a table with rank, id, downloads,
  likes, trending score and last modified. Pipes and newlines
  in cell values are escaped so the table stays well-formed.

All input data is treated as data, never executed. The tool
only reads a local JSONL file and writes local output; it
fetches, uploads and publishes nothing.

## Usage

~~~bash
cd tools/hf-trending-summary
python3 summarize.py ../hf-trending-audit/datasets/hf-trending-2026-12-04.jsonl
python3 summarize.py ../hf-trending-audit/datasets/hf-trending-2026-12-04.jsonl --top 5
python3 summarize.py fixture.jsonl --top 3 --output /tmp/summary.md
python3 self_test.py
~~~

Exit codes: 0 = wrote the summary; 2 = unreadable, malformed or
header-mismatched input, or an invalid `--top` (message on
stderr).

## Test command

Exact test command: `cd tools/hf-trending-summary && python3 self_test.py`

The self-test runs with no arguments and no network in a temp
directory: it checks the fixture header and row count, the
sort order and id tie-break, the exact Markdown for the top 3,
that `--top` larger than the row count caps at the row count,
pipe escaping, `--output` file contents, and exit code 2 for a
missing header, a `row_count` mismatch, a missing file and
`--top 0`. No pass is claimed here; the host runner writes its
own output to `SELFTEST_OUTPUT.md` in this folder.

## Files

- `summarize.py` — the summarizer (stdlib only).
- `fixture.jsonl` — committed fixture: header plus 4 rows,
  deliberately unsorted, including a `trendingScore` tie and
  invented example ids/numbers (not live API data).
- `self_test.py` — standalone self-test (see above).
- `README.md` — this file.

## What is untested / could not be confirmed

- No live Hugging Face fetch happens in this step, and no live
  `hf-trending-audit` dataset was read here, so a real snapshot's
  field types, sizes and any header differences could not be
  confirmed. Numeric cells are rendered with `str()` on the
  parsed JSON values, so a live snapshot using e.g. string
  numbers would render them unchanged.
- Only the first data line count is checked against the header
  `row_count`; duplicate ids are not de-duplicated.
- Summaries are plain Markdown tables; no HTML, charts or
  publishing is provided.

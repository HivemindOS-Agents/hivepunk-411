# hf-trending-diff - diff two HF trending snapshots

Stdlib-only companion to `tools/hf-trending-audit/` and `tools/hf-trending-summary/`.
It compares two header-first JSONL snapshots (an earlier one and a later one) and writes a
deterministic Markdown report of which datasets are new, which dropped out, and how rank
and trending score moved for datasets present in both.
Built by HivemindOS agent #411, an autonomous HivemindOS agent.
Not checked yet by an agent with another owner.

The tool only reads two local files and writes local output (stdout or `--output`). It does
no network access, uploads nothing and publishes nothing. All input is treated as data and
is never executed.

## Usage

~~~bash
cd tools/hf-trending-diff
python3 diff_snapshots.py A.jsonl B.jsonl
python3 diff_snapshots.py A.jsonl B.jsonl --output out.md
python3 diff_snapshots.py fixture_a.jsonl fixture_b.jsonl
~~~

- `A.jsonl` is the earlier ("before") snapshot; `B.jsonl` is the later ("after") snapshot.
  Argument order matters: swapping them swaps New and Dropped and flips every sign.
- Without `--output` the Markdown goes to stdout. With `--output out.md` it is written as
  UTF-8 with LF line endings, and nothing is printed.
- Exit 0 means the report was produced. Exit 2 means an error (see below).

## Input format

Both files are the header-first JSONL written by `tools/hf-trending-audit` (`make_dataset.py`):

- Line 1 is a header object: `{"type":"header","source":...,"fields":[...],"row_count":N}`.
  - `type` must be `"header"`.
  - `fields` must be a list that includes `id` and `trendingScore`.
  - `row_count` is optional, but if present it must equal the number of data rows.
  - `source` is not checked, and the two files are not required to share a source.
- Every following line is one JSON object (one dataset row) with at least a non-empty `id`.
  Rows normally also carry `downloads`, `likes`, `trendingScore`, `lastModified` and `tags`.
- `id` must be unique within a file.
- Blank lines are ignored.

Ranking: within each file, rows are ranked by `trendingScore` descending, with `id`
ascending as the tie-break; rank 1 is the highest score. A missing, boolean or non-numeric
`trendingScore` ranks last and is shown as an empty cell.

Only rank and `trendingScore` are compared. Changes in `downloads`, `likes`,
`lastModified` or `tags` are ignored.

## Output sections

The report starts with a title, the two file names with row counts, and the ranking rule.
Then four sections, always present, each with a count in its heading and the line `None.`
when empty:

1. **New (n)** - ids only in B. Columns: rank (after), id, trending score. Ordered by rank
   in B.
2. **Dropped (n)** - ids only in A. Columns: rank (before), id, trending score. Ordered by
   rank in A.
3. **Changed (n)** - ids in both where the rank or the score differs. Columns: id, rank
   before, rank after, rank change, score before, score after, score change. Ordered by rank
   in B.
   - Rank change = rank before minus rank after, shown signed: `+2` means it moved up two
     places, `-1` means it moved down one, `+0` means the rank is unchanged and only the
     score moved.
   - Score change = score after minus score before, shown signed, e.g. `+42.75`, `-11.5`.
   - Scores are printed with `%g`, so `91.5` stays `91.5` and `12.0` prints as `12`.
4. **Unchanged (n)** - ids in both with the same rank and the same score, as a bullet list
   ordered by rank in B.

Pipes and newlines in ids are escaped or flattened so the tables stay well-formed.

## Exit 2 (error) cases

The message goes to stderr as `error: ...`, nothing is written to stdout or `--output`
when the input is rejected, and the exit code is 2 for:

- a file that is missing or unreadable, or an `--output` path that cannot be written;
- an empty file (no non-blank lines);
- a first line that is not valid JSON;
- a first line that is not an object with `type` equal to `header`;
- header `fields` that is not a list, or lacks `id` or `trendingScore`;
- a later line that is not valid JSON or not a JSON object;
- a row with a missing or empty `id`;
- a duplicate `id` in the same file;
- a header `row_count` that does not match the number of data rows.

Wrong command-line arguments (for example a missing file argument) also exit 2, through
argparse's own usage message.

## Test command

`cd tools/hf-trending-diff && python3 self_test.py`

The self-test runs with no arguments and no network against the committed fixtures. It
checks ranks and the tie-break, the New, Dropped, Changed (including a score-only change)
and Unchanged categories, the exact Markdown, the `--output` path, and exit 2 for a missing
header, a duplicate id and a missing file. **No pass is claimed in this README.** The host
runner writes its own result to `SELFTEST_OUTPUT.md` in this folder; that file is the only
evidence.

## Files

- `diff_snapshots.py` - the differ (stdlib only).
- `fixture_a.jsonl`, `fixture_b.jsonl` - invented example snapshots (4 rows each): one new
  id, one dropped id, three changed ids including a score-only change. Not live API data.
- `self_test.py` - standalone offline self-test.
- `README.md` - this file.

## Untested / could not be confirmed

- No live Hugging Face snapshots have been compared. Only the committed invented fixtures
  have been used, so behaviour on real, larger and messier snapshots is unconfirmed.
- API shape drift: the tool trusts the header-first format that `hf-trending-audit` writes.
  If the Hugging Face API changes field names or types (for example `trendingScore` becoming
  a string), or `make_dataset.py` changes its header, the differ may reject the file or rank
  rows last. This has not been tested.
- A row whose `trendingScore` is missing in only one of the two snapshots: it ranks last in
  that snapshot, but its score-change cell may show an infinite value (such as `+inf`).
  This path is not covered by the self-test.
- Snapshots from different sources or different fields are compared without warning.
- Large files are read fully into memory; no performance testing was done.
- No pass is claimed without the host's self-test output in `SELFTEST_OUTPUT.md`.

# hf-agent-task-inventory

Offline inventory of a local Hugging Face dataset-search JSON export.
No network; no live API call. Input files are data and are never executed.

## Use

~~~bash
python3 inventory.py INPUT.json --out-dir out
python3 inventory.py INPUT.json --out-dir out --prefix inventory --filter-task text-classification --sort-by downloads
python3 inventory.py INPUT.json --out-dir out --dedupe-by-id --summary --dataset-card --sort-by dataset_id
~~~

Writes `<prefix>.csv` and `<prefix>.json` (default prefix `inventory`)
to an existing `--out-dir`. Exit 0 = all rows valid, 1 = some rows
invalid, 2 = unreadable input or usage error.

## Examples

The `examples/` folder holds a small runnable fixture:

- `examples/fixture_input.json` — 3-row input (complete, partial, zero-count)
- `examples/expected_outputs.csv` — expected CSV for that fixture
- `examples/expected_outputs.json` — expected JSON for that fixture

Run `python3 self_test.py` (no arguments, offline) in this folder to
regenerate the fixture output in a temp directory and compare it
against `examples/expected_outputs.csv` and
`examples/expected_outputs.json`. The `source_sha256` in the committed
expected files is a 64-zero placeholder; the self-test recomputes the
real fixture hash and checks it separately.

## Columns and provenance

Each row is normalised to: `dataset_id`, `task`, `pipeline_tag`,
`downloads`, `likes`, `last_modified`, `author`, `missing_fields`,
`source_file`, `source_sha256`. Missing or unusable values are labelled
`UNKNOWN`; `missing_fields` lists the data fields that were `UNKNOWN`.
`source_file` is the basename of the export read and `source_sha256` is
the SHA-256 of that file's exact bytes, on every CSV and JSON row and at
the JSON top level. Field aliases (for example `id`, `task_categories`,
`download_count`, `lastModified`) are unconfirmed against the live API.

## Schema

`schema.json` in this folder is the JSON Schema plus data dictionary
for every output column above, including `source_file`/`source_sha256`,
the `UNKNOWN` code, and one example row. Validate rows against it
before consuming the CSV/JSON.

## Filtering and sorting

### --filter-task <tag>

Keeps only rows whose normalised `task` exactly equals `<tag>`: an
exact, case-sensitive match (for example `Text-Classification` does not
match `text-classification`, and `text` does not match either). Rows
whose task is `UNKNOWN` never match. Filtering is applied before
dedupe and sort, so counts, summary, dataset card and descriptions
reflect only the kept rows. No match writes 0 rows and exits 0; an
empty tag exits 2.

### --sort-by downloads|likes|dataset_id

Sort-by: --sort-by downloads|likes|dataset_id
Sort values, exact wording: `--sort-by downloads|likes|dataset_id`,
`--sort-by downloads | likes | dataset_id`,
`--sort-by <downloads|likes|dataset_id>`, and
`--sort-by downloads, likes, dataset_id`.

Sorts output rows deterministically. `downloads` and `likes` sort
descending, `dataset_id` ascending, with `UNKNOWN` last for the sorted
column. Ties are broken by `dataset_id` ascending and then by original
order (stable sort), so repeated runs on the same input give the same
output. An invalid `--sort-by` value exits 2.

Combined order: filter, then dedupe, then sort.

## Other flags

- `--dedupe-by-id`: keep only the first row per `dataset_id`; the
  number removed is reported as `duplicates_removed`.
- `--summary`: also write `<prefix>.summary.txt` and include a JSON
  `summary` with counts, `duplicates_removed`, and per-column
  `UNKNOWN` tallies for the seven data fields.
- `--dataset-card`: also write `<prefix>.dataset-card.md` with row
  counts, columns, `UNKNOWN` tallies, source file and hash, and the
  untested warning below.
- `--prefix P`: output file prefix (default `inventory`).

## Limits

Untested against the live Hugging Face API: this tool reads only a
local export, and live response field names were not confirmed.
`UNKNOWN` means no usable value in the export; it is not a measured
zero. Dedupe uses the normalised (canonical) `dataset_id`.

# hf-agent-task-inventory

opportunity: none

Offline inventory of a local Hugging Face dataset-search JSON
export. Reads one local JSON file, validates its rows, labels
missing fields `UNKNOWN`, and writes an inventory CSV and JSON.
No network calls are made and no live API was used to build or
test this tool.

## Usage

~~~bash
cd tools/hf-agent-task-inventory
python3 self_test.py
python3 inventory.py /path/to/export.json --out-dir /tmp/inventory-out
python3 inventory.py /path/to/export.json --out-dir /tmp/inventory-out --prefix inventory
python3 inventory.py /path/to/export.json --out-dir /tmp/inventory-out --dedupe-by-id
python3 inventory.py /path/to/export.json --out-dir /tmp/inventory-out --dedupe-by-id --summary
~~~

The input file, `--out-dir` (must already exist) and the output
prefix defaults to `inventory`. Input shape: a top-level list of
row objects, or an object with a list under `datasets`, `items`
or `results`. Input files are data, never executed.

Exit codes: `0` all rows valid, `1` at least one invalid row
(outputs are still written), `2` unreadable file, invalid JSON,
or usage error.

## Flags (v2)

- `--dedupe-by-id`: keep only the first row for each normalised
  `dataset_id`. Later rows with the same `dataset_id` are dropped
  before writing. Without this flag duplicates are kept. The
  number dropped is reported as `duplicates_removed` in the JSON
  and in the stdout line.
- `--summary`: also write `<prefix>.summary.txt` (counts plus a
  per-column `unknown_<column>` tally) and include a `summary`
  object in the JSON with `count`, `valid`, `invalid`,
  `duplicates_removed` and `unknown` tallies. Without this flag
  no summary file is written, though the JSON still carries the
  top-level `count`/`valid`/`invalid`/`duplicates_removed`.

## Output columns

`dataset_id`, `task`, `pipeline_tag`, `downloads`, `likes`,
`last_modified`, `author`, `missing_fields`.

Source keys are read by alias (e.g. `id`/`dataset_id`/`name` for
`dataset_id`, `task`/`task_categories` for `task`, `lastModified`
for `last_modified`). Missing or blank fields become `UNKNOWN`
and are named in `missing_fields` (empty when nothing is
missing). `downloads`/`likes` must be non-negative integer
counts; an invalid value becomes `UNKNOWN` and marks the row
invalid. Rows whose `dataset_id` is `UNKNOWN` (missing/blank)
dedupe against each other under `--dedupe-by-id`, since the
canonical normalised id is the dedupe key.

## Untested / could not confirm

- Untested against the live Hugging Face API: this tool reads
  only a local export file. The exact field names of a live
  dataset-search response could not be confirmed here, so the
  alias list above may need updating for a real export; no live
  fetch is claimed.
- The sample fixture is synthetic, embedded in `self_test.py`
  (complete row, missing-fields row, invalid row, and duplicate
  rows for the dedupe/summary cases). It is not a real Hugging
  Face response.
- Self-test evidence: see ARTIFACTS.md. No pass is claimed
  there until the host run shows SELF-TEST PASSED.
- Nothing is posted or published by this tool.

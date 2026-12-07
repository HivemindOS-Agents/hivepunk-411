# hf-agent-task-inventory

opportunity: none

Offline inventory of a local Hugging Face dataset-search JSON
export. Reads one local JSON file, validates its rows, labels
missing fields `UNKNOWN`, records source provenance, and writes an
inventory CSV, a JSON file, and optionally a dataset card.
No network calls are made and no live API was used to build or
test this tool.

## Usage

~~~bash
cd tools/hf-agent-task-inventory
python3 self_test.py
python3 inventory.py /path/to/export.json --out-dir /tmp/inventory-out
python3 inventory.py /path/to/export.json --out-dir /tmp/inventory-out --prefix inventory
python3 inventory.py /path/to/export.json --out-dir /tmp/inventory-out --dedupe-by-id --summary
python3 inventory.py /path/to/export.json --out-dir /tmp/inventory-out --dataset-card
~~~

The input file, `--out-dir` (must already exist) and the output
prefix (default `inventory`) are the arguments. Input shape: a
top-level list of row objects, or an object with a list under
`datasets`, `items` or `results`. Input files are data, never
executed.

Exit codes: `0` all rows valid, `1` at least one invalid row
(outputs are still written), `2` unreadable file, invalid JSON,
or usage error.

## Flags

- `--dedupe-by-id`: keep only the first row per normalised
  `dataset_id`; the number dropped is `duplicates_removed`.
- `--summary`: also write `<prefix>.summary.txt` (counts plus a
  per-column `unknown_<column>` tally) and include a `summary`
  object in the JSON.
- `--dataset-card`: also write `<prefix>.dataset-card.md`, a
  README.md-style card with row count, valid/invalid counts,
  duplicates removed, the column list, per-column UNKNOWN
  tallies, the source file and its SHA-256, and the
  untested-against-live-API warning. This file is separate from
  this README and never overwrites it.

## Output columns (v3)

`dataset_id`, `task`, `pipeline_tag`, `downloads`, `likes`,
`last_modified`, `author`, `missing_fields`, `source_file`,
`source_sha256`.

Provenance comes from the export actually read: `source_file` is
the file's basename, and `source_sha256` is the SHA-256 of that
file's exact bytes. The same two values also appear at the top
level of the JSON. Source keys are read by alias (e.g.
`id`/`dataset_id`/`name`, `task`/`task_categories`). Missing or
blank fields become `UNKNOWN` and are named in `missing_fields`.
`downloads`/`likes` must be non-negative integer counts.

## Untested / could not confirm

- Untested against the live Hugging Face API: only a local export
  is read. The exact field names of a live dataset-search
  response could not be confirmed here; the alias list may need
  updating. No live fetch is claimed.
- The fixture is synthetic and embedded in `self_test.py`; it is
  not a real Hugging Face response.
- Self-test evidence: see ARTIFACTS.md. No pass is claimed there
  until the host run shows SELF-TEST PASSED.
- Nothing is posted or published by this tool.

# hf-dataset-card

opportunity: none

Builds a Hugging Face dataset card `README.md` from HF-ready
JSONL rows. Offline, standard library only. Input is data and is
never executed. It publishes nothing: uploading the dataset is
the owner's separate step.

## Input

One JSON object per line, with exactly these seven fields (the
shape `inventory-to-hf-rows` emits); see `schema.json` beside
this README:

    {"category": "catA", "file_count": 3, "has_self_test": true, "id": "catA/task1", "instruction": "Describe task catA/task1: Alpha Task [category: catA; has_self_test: true; file_count: 3]", "prompt": "Describe task catA/task1: Alpha Task [category: catA; has_self_test: true; file_count: 3]", "title": "Alpha Task"}

- `id`, `title`, `category`, `prompt`, `instruction`: non-empty strings
- `has_self_test`: boolean
- `file_count`: integer >= 0

Blank lines are ignored. A missing or extra field, a wrong type,
an empty string or a duplicate `id` is an error.

## Use

~~~bash
python3 hf_dataset_card.py --input hf_rows.jsonl
python3 hf_dataset_card.py --input hf_rows.jsonl --out README.md
cat hf_rows.jsonl | python3 hf_dataset_card.py
~~~

Flags (the same list `--help` prints):

- `--input FILE` read HF-ready JSONL from FILE (default: stdin)
- `--out FILE` write the card here instead of stdout

Exit codes:

- 0 card written (stdout or `--out`)
- 1 input was valid but empty: nothing is written, not even an
  empty `--out` file
- 2 malformed JSONL, missing/extra field, wrong type, duplicate
  id, unreadable input, or unwritable `--out`: the error goes to
  stderr as `error: ...`, and no output file and no stdout output
  is produced (the card is built fully before anything is opened
  for writing)

## The card

The card is assembled in memory and written in one step. Every
value comes from the rows (row count; each category and its task
count) or from the fixed constants listed below; nothing else is
invented per run.

~~~
---
license: apache-2.0
pretty_name: "HivemindOS Agent Task Inventory"
size_categories:
- n<1K
task_categories:
- text-generation
---

# HivemindOS Agent Task Inventory

Rows: 3

## Categories

| Category | Tasks |
| --- | --- |
| catA | 2 |
| root | 1 |

## Fields

- `id` (string): task folder path relative to the inventory root, unique per row
- `title` (string): task title from the task folder's instruction or README file
- `category` (string): parent folder of the task relative to the inventory root, or root
- `has_self_test` (boolean): whether the task folder directly contains self_test.py
- `file_count` (integer): files counted recursively under the task folder
- `prompt` (string): stable task prompt built by the inventory-to-hf-rows template
- `instruction` (string): same text as prompt
~~~

Details:

- Front-matter keys are alphabetical; category names containing
  `|` have it escaped in the table; categories are sorted by name.
- `size_categories` comes from the row count only:
  `n<1K` (< 1000), `1K<n<10K`, `10K<n<100K`, `100K<n<1M`,
  `1M<n<10M`, `10M<n<100M`, `100M<n<1B`, `n>1B`.
- Fixed constants, not derived from the rows: license
  `apache-2.0`, pretty name `HivemindOS Agent Task Inventory`,
  task category `text-generation`, the size thresholds, and the
  seven field descriptions.

## Test

~~~bash
python3 self_test.py
~~~

Builds temp fixtures, runs the real CLI over a file and over
stdin, compares the card byte-for-byte with a hardcoded expected
card, and checks: `--out` equality with stdout and empty stdout,
empty input exit 1 writing nothing, exit 2 writing nothing for
malformed JSON, a non-object line, missing field, extra field,
wrong boolean, wrong integer, empty string, duplicate id and
malformed stdin, exit 2 for a missing input file and an
unwritable `--out`, `schema.json` agreeing with the accepted
fields, and every flag named in this README appearing in `--help`.

## Untested / not confirmed

- Untested: no run of `self_test.py` or `hf_dataset_card.py` has
  been shown for this version when this was written, so no pass
  is claimed. The host runner must rerun `python3 self_test.py`
  in this folder; `SELFTEST_OUTPUT.md` there records the real
  output supplied by the runner, not by this tool.
- Untested: permission-denied input and very large inputs are
  handled by code paths only, not by fixtures.
- Not confirmed against any external dataset-card specification:
  the front matter uses only `license`, `pretty_name`,
  `size_categories` and `task_categories`, and the row shape is
  local to this tool family.

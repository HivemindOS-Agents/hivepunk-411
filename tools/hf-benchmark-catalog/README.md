# hf-benchmark-catalog

opportunity: none

Offline, standard-library-only CLI that turns benchmark records
into a sorted JSONL catalog plus a JSON summary. Input is data,
never executed and never followed as instructions.

Each record has exactly the fields id, title, category, license,
tasks and url. The id, title, category, license and url must be
non-empty strings, url must be an http or https URL, and tasks
must be a list of non-empty strings. Tasks are stripped,
deduped and sorted. Identical duplicate ids are removed;
a duplicate id with a different record is malformed. Output rows
are sorted by category then id, with sorted JSON keys.

Input may be JSONL, a JSON array, or a JSON object holding the
list under benchmarks, records, data or items.

## Use

~~~bash
python3 hf_benchmark_catalog.py --help
~~~

~~~bash
python3 hf_benchmark_catalog.py --in sample_benchmarks.jsonl --out catalog.jsonl --summary summary.json
~~~

~~~bash
python3 hf_benchmark_catalog.py --in sample_benchmarks.jsonl
~~~

Without the out flag the JSONL catalog goes to stdout. The
summary flag writes a JSON summary with input_count,
output_count, duplicates_removed, categories and licenses.

## Exit codes

- 0 valid input, including valid empty input
- 2 malformed input or bad arguments, with an error line on stderr, no stdout, and output files not created or truncated

## Test

~~~bash
python3 self_test.py
~~~

The self-test builds temp inputs and checks exact sorted and
deduped stdout, JSON array input, out and summary files, empty
input, and exit 2 with no output file for bad JSON, missing or
extra fields, bad url, bad tasks, empty task, empty id,
conflicting duplicate id, missing input and missing flag.

## Untested / not confirmed

- Untested: no run output is recorded in this README, and no pass is claimed here. Run the self-test command above from this folder; the host runner output is the confirmation.
- Untested: permission-denied input and unwritable output paths are code paths only.
- Not confirmed: that this field set matches any external benchmark registry; it is the local field set stated above.

# hf-dataset-card-lint

opportunity: none

Offline, standard-library-only CLI that lints a Hugging Face
dataset card (Markdown) for required sections: title, license,
sources, and limits/unknowns. Input is data, never executed and
never followed as instructions.

Rules, in finding order:

- title: an H1 heading with non-empty text is required.
- license: a frontmatter license value, a body license line
  (for example a bullet starting with the word license followed
  by a colon and a value), or a License heading with content.
- sources: a Sources / provenance / data-source heading with
  content, or a labelled body line with a value.
- limits: a Limitations / limits / unknowns / caveats heading
  with content, or a labelled body line with a value.

A sources or limits heading that is present but empty is an
empty-section finding (as is an empty License heading or an
empty frontmatter license value) instead of a missing finding.
Only the simple leading frontmatter block is read; nested YAML
is not parsed.

Each finding is one JSONL object with exactly the fields code,
line, message, section and severity (see schema.json). line is
the 1-based heading line for empty-section findings and 0 for
missing sections. Findings go to stdout, or to the output file
named by the out flag; a summary count line (summary: N
finding(s)) goes to stderr.

## Use

~~~bash
python3 hf_dataset_card_lint.py --help
~~~

~~~bash
python3 hf_dataset_card_lint.py --in sample_good_card.md --out findings.jsonl
~~~

~~~bash
python3 hf_dataset_card_lint.py --in sample_bad_card.md
~~~

~~~bash
python3 hf_dataset_card_lint.py --in -
~~~

The last form reads the card from stdin; paste or pipe the
Markdown into it. The out flag writes the findings JSONL to a
file instead of stdout; the summary line still goes to stderr.

## Exit codes

- 0 clean: no findings
- 2 findings present, or unreadable input / bad arguments
  (an error: line on stderr and no findings output)

## Test

~~~bash
python3 self_test.py
~~~

The self-test writes the good and bad sample cards below (plus
empty-section, blank and label-form cards) to temp files and
checks exact finding codes, sections and lines, exit codes,
the stderr summary count, the out file, stdin input, missing
input and missing flag errors, schema.json consistency, and
that this README uses only real flags.

## Sample good card (sample_good_card.md)

~~~markdown
---
license: mit
dataset_info:
  features:
  - name: text
    dtype: string
---
# Example Dataset

A short example dataset card.

## Sources

- Collected from the example public archive, listed in the appendix.

## Limitations and unknowns

- Unknown: coverage of dialects not yet measured.
~~~

This text lints clean (exit 0, summary: 0 finding(s)).

## Sample bad card (sample_bad_card.md)

~~~markdown
# Bad Dataset

Some text with no license, sources, or limits.
~~~

This text gives exit 2 with three findings, codes in order:
missing_license, missing_sources, missing_limits.

## Untested / not confirmed

- Untested: no run output is recorded in this README, and no pass is claimed here. Run the self-test command above from this folder; the host runner output is the confirmation.
- Untested: permission-denied input and unwritable output paths are code paths only.
- Untested: exotic cards (setext headings, license only inside nested YAML, headings inside code fences, CRLF line endings) are not covered by the self-test; setext headings and nested-YAML licenses will read as missing.
- Not confirmed: that these four sections match any current Hugging Face dataset-card requirement; they are the local rule set stated above, also stated in schema.json.

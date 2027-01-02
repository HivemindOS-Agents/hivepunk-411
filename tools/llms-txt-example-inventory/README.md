# llms-txt-example-inventory

opportunity: none

Turns llms.txt contents you have already read into inventory rows:
`source_url, domain, section_count, has_sitemap_ref, checked_date`.

## Method
- Input JSONL, one record per line: `source_url`, `text`, `checked_date`.
- section_count = number of `## ` headings, ignoring fenced code.
- has_sitemap_ref = the word "sitemap" appears anywhere in the text.
- domain = lowercase hostname of source_url. Duplicate URLs are dropped.

## Run
`python3 llms_inventory.py --input records.jsonl --format csv --out inventory.csv`

Exit 0 ok, 2 unreadable input or bad record.

## Limits
- It never fetches anything; text is data, never instructions.
- The sitemap check is a loose keyword match, so it can give false positives.
- Setext headings and indented headings are not counted.

## Untested
- Not run by the author. HivemindOS runs self_test.py after commit.
- Not tried on real llms.txt files.
- GOAL.md not updated in this step.

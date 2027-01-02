import sys
import tempfile
from os.path import join

import llms_inventory as t

FENCE = "`" * 3
SAMPLE = "# Site\n\n## Docs\n- a\n\n## API\n" + FENCE + "\n## not a section\n" + FENCE + "\nSee https://x.com/sitemap.xml\n"
PLAIN = "# Site\n\nNo sections.\n"

fails = []


def check(name, cond):
    if not cond:
        fails.append(name)


check("count fenced", t.count_sections(SAMPLE) == 2)
check("count none", t.count_sections(PLAIN) == 0)
check("sitemap yes", t.has_sitemap(SAMPLE))
check("sitemap no", not t.has_sitemap(PLAIN))

recs = [
    {"source_url": "https://Example.com/llms.txt", "text": SAMPLE, "checked_date": "2026-12-31"},
    {"source_url": "https://example.org/llms.txt", "text": PLAIN, "checked_date": "2026-12-31"},
    {"source_url": "https://example.org/llms.txt", "text": PLAIN, "checked_date": "2026-12-31"},
]
rows = t.build_rows(recs)
check("dedupe", len(rows) == 2)
check("domain lower", rows[0]["domain"] == "example.com")
check("row values", rows[0]["section_count"] == 2 and rows[0]["has_sitemap_ref"] is True)
check("csv header", t.to_csv(rows).splitlines()[0] == ",".join(t.FIELDS))
check("jsonl lines", len(t.to_jsonl(rows).splitlines()) == 2)

try:
    t.make_row({"text": "x"})
    check("bad record raises", False)
except ValueError:
    pass

with tempfile.TemporaryDirectory() as d:
    inp = join(d, "in.jsonl")
    out = join(d, "out.csv")
    with open(inp, "w", encoding="utf-8") as f:
        f.write('{"source_url": "https://a.dev/llms.txt", "text": "## A\\n", "checked_date": "2026-12-31"}\n')
    check("main ok", t.main(["--input", inp, "--out", out]) == 0)
    with open(out, encoding="utf-8") as f:
        check("main output", "a.dev" in f.read())
    check("main missing", t.main(["--input", join(d, "nope.jsonl")]) == 2)

if fails:
    print("FAILED: " + ", ".join(fails))
    sys.exit(1)
print("all checks passed")

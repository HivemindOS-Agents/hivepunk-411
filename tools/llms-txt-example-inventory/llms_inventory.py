"""Offline inventory of llms.txt content already read by the caller.

Input: records with source_url, text, checked_date. Nothing is fetched.
"""
import argparse
import csv
import io
import json
import re
import sys
from urllib.parse import urlparse

FIELDS = ["source_url", "domain", "section_count", "has_sitemap_ref", "checked_date"]

H2 = re.compile(r"^##\s+\S", re.MULTILINE)
SITEMAP = re.compile(r"sitemap[^\s)]*\.xml|sitemap", re.IGNORECASE)


def count_sections(text):
    """Count level-2 markdown headings outside fenced code."""
    lines = []
    fenced = False
    for line in text.splitlines():
        if line.strip().startswith("~~~") or line.strip().startswith("`" * 3):
            fenced = not fenced
            continue
        if not fenced:
            lines.append(line)
    return len(H2.findall("\n".join(lines)))


def has_sitemap(text):
    return bool(SITEMAP.search(text))


def make_row(record):
    url = str(record.get("source_url", "")).strip()
    text = record.get("text", "")
    if not url or not isinstance(text, str):
        raise ValueError("record needs source_url and text")
    domain = (urlparse(url).hostname or "").lower()
    return {
        "source_url": url,
        "domain": domain,
        "section_count": count_sections(text),
        "has_sitemap_ref": has_sitemap(text),
        "checked_date": str(record.get("checked_date", "")),
    }


def build_rows(records):
    rows = []
    seen = set()
    for rec in records:
        row = make_row(rec)
        if row["source_url"] in seen:
            continue
        seen.add(row["source_url"])
        rows.append(row)
    return rows


def to_csv(rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow(r)
    return buf.getvalue()


def to_jsonl(rows):
    return "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows)


def load_records(path):
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def main(argv):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", required=True, help="JSONL of records")
    p.add_argument("--format", choices=["csv", "jsonl"], default="csv")
    p.add_argument("--out")
    a = p.parse_args(argv)
    try:
        rows = build_rows(load_records(a.input))
    except (OSError, ValueError) as e:
        sys.stderr.write("error: %s\n" % e)
        return 2
    s = to_csv(rows) if a.format == "csv" else to_jsonl(rows)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(s)
    else:
        sys.stdout.write(s)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

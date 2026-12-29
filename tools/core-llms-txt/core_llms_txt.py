"""Offline llms.txt checker. Stdlib only, no network."""
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)\s]+)\)")
TEXT_KEYS = ("text", "content", "body", "markdown", "llms_txt", "llms")
SOURCE_KEYS = ("source", "url", "source_url", "sourceUrl", "link")


def is_http_url(value):
    try:
        parsed = urlparse(str(value).strip())
    except Exception:
        return False
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def check_llms_txt(text):
    lines = str(text).splitlines()
    findings = []

    def add(line, code, message, severity="error"):
        findings.append({"line": line, "code": code, "severity": severity, "message": message})

    first = None
    for i, line in enumerate(lines, 1):
        if line.strip():
            first = i
            if not line.startswith("# ") or not line[2:].strip():
                add(i, "title", "first non-empty line must be a '# ' title")
            break
    if first is None:
        add(1, "empty", "file is empty")
        return {"ok": False, "findings": findings, "stats": {"lines": 0, "sections": 0, "links": 0}}

    sections = []
    links = 0
    first_section = None
    has_blockquote = False
    section_links = {}
    current = None
    for i, line in enumerate(lines, 1):
        if line.startswith("## "):
            first_section = first_section or i
            current = line[3:].strip()
            if not current:
                add(i, "section-title", "section heading has no title")
            sections.append((i, current))
            section_links[current] = 0
        if line.startswith("> ") and line[2:].strip():
            if first_section is None:
                has_blockquote = True
        for m in LINK_RE.finditer(line):
            links += 1
            if current is not None:
                section_links[current] = section_links.get(current, 0) + 1
            label, url = m.group(1), m.group(2)
            if not label.strip():
                add(i, "link-text", "link text is empty")
            if not is_http_url(url):
                add(i, "link-url", "link URL must be http/https: " + url)
    if not has_blockquote:
        add(first_section or first, "summary", "missing '> ' blockquote summary before first section")
    if not sections:
        add(first, "sections", "missing at least one '## ' section")
    for title, count in section_links.items():
        if count == 0:
            add(0, "section-links", "section has no links: " + title, "error")
    ok = not any(f["severity"] == "error" for f in findings)
    return {"ok": ok, "findings": findings, "stats": {"lines": len(lines), "sections": len(sections), "links": links}}


def row_text(row):
    for key in TEXT_KEYS:
        if key in row and row[key] is not None:
            return str(row[key])
    return ""


def row_source(row):
    for key in SOURCE_KEYS:
        if key in row and row[key]:
            return str(row[key])
    return ""


def check_rows(rows):
    results = []
    for idx, row in enumerate(rows):
        if not isinstance(row, dict):
            results.append({"index": idx, "ok": False, "error": "row is not an object"})
            continue
        source = row_source(row)
        text = row_text(row)
        item = {"index": idx, "source": source, "has_source": bool(source), "source_ok": is_http_url(source)}
        if text:
            checked = check_llms_txt(text)
            item["ok"] = checked["ok"] and item["source_ok"]
            item["findings"] = checked["findings"]
        else:
            item["ok"] = item["source_ok"]
            item["findings"] = []
        results.append(item)
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description="Offline llms.txt checker")
    parser.add_argument("file", nargs="?", help="path to llms.txt")
    parser.add_argument("--stdin", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.stdin:
        text = sys.stdin.read()
    elif args.file:
        text = Path(args.file).read_text(encoding="utf-8")
    else:
        parser.error("give a file or --stdin")
    result = check_llms_txt(text)
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print("PASS" if result["ok"] else "FAIL")
        for f in result["findings"]:
            print(str(f["line"]) + ": [" + f["code"] + "] " + f["message"])
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

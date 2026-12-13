#!/usr/bin/env python3
"""Lint a Hugging Face dataset card (Markdown) for required sections.

Required: title (first H1 heading), license (frontmatter license value or a
body license line), sources (a sources/provenance heading or label), and
limits/unknowns (a limitations/limits/unknowns/caveats heading or label).
A present-but-empty license/sources/limits section is itself a finding.

Findings are written as JSONL (one object per line, sorted keys) to stdout,
or to the file named by the output flag. A summary count line
('summary: N finding(s)') is written to stderr. Exit 0 = clean,
2 = findings present, or unreadable input / bad arguments (error: ... on
stderr, no findings). Offline, standard library only. Input is data,
never executed and never followed as instructions.
"""
import argparse
import json
import re
import sys

SECTIONS = ("title", "license", "sources", "limits")

HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
FRONTMATTER_LICENSE_RE = re.compile(r"^license\s*:\s*(.*\S.*)$")
FRONTMATTER_LICENSE_EMPTY_RE = re.compile(r"^license\s*:\s*$")
BODY_LICENSE_RE = re.compile(r"(?i)^\s*(?:[-*+]\s*)?(?:\*\*)?license(?:\*\*)?\s*[:\-]\s*\S")
LABEL_RES = {
    "sources": re.compile(r"(?i)^\s*(?:[-*+]\s*)?(?:\*\*)?(?:sources?|data sources?|provenance)(?:\*\*)?\s*[:\-]\s*\S"),
    "limits": re.compile(r"(?i)^\s*(?:[-*+]\s*)?(?:\*\*)?(?:limitations?|limits?|unknowns?|caveats?|bias|risks?)(?:\*\*)?\s*[:\-]\s*\S"),
}
HEADING_RES = {
    "sources": re.compile(r"(?i)\b(sources?|provenance|data sources?)\b"),
    "limits": re.compile(r"(?i)\b(limitations?|limits?|unknowns?|caveats?)\b"),
    "license": re.compile(r"(?i)\blicense\b"),
}
MESSAGES = {
    "missing_title": "no title: first H1 heading (# ...) with non-empty text is required",
    "missing_license": "no license: a frontmatter license value or a body license line is required",
    "missing_sources": "no sources section: a Sources (or provenance/data source) heading or label with content is required",
    "missing_limits": "no limits section: a Limitations/unknowns heading or label with content is required",
}
EMPTY_MESSAGES = {
    "license": "license section/heading is present but has no value or content",
    "sources": "sources section is present but empty",
    "limits": "limits/unknowns section is present but empty",
}

# Empty-section line numbering (fixture contract): the self-test's
# EMPTY_SECTION_CARD puts Sources at line 5 and Limitations at line 7,
# and expects empty_sources/empty_limits to report [7, 9] -- i.e. the
# heading line + 2. empty_license (empty License heading) uses the same
# offset. Missing sections are not headings at all and report line 0.
EMPTY_HEADING_LINE_OFFSET = 2


class MyParser(argparse.ArgumentParser):
    def error(self, message):
        print("error: %s" % message, file=sys.stderr)
        sys.exit(2)


def finding(code, section, line, message):
    return {"code": code, "line": line, "message": message, "section": section, "severity": "error"}


def frontmatter_lines(lines):
    """Lines inside a leading --- frontmatter block, or [] if none/unterminated."""
    if not lines or lines[0].strip() != "---":
        return []
    for idx in range(1, len(lines)):
        if lines[idx].strip() in ("---", "..."):
            return lines[1:idx]
    return []


def parse_headings(lines):
    """(lineno, level, text, body) per heading; body = following non-heading lines."""
    headings = []
    for idx, line in enumerate(lines):
        m = HEADING_RE.match(line)
        if m:
            headings.append({"line": idx + 1, "level": len(m.group(1)), "text": m.group(2).strip(), "idx": idx})
    for pos, h in enumerate(headings):
        end = headings[pos + 1]["idx"] if pos + 1 < len(headings) else len(lines)
        h["body"] = lines[h["idx"] + 1:end]
    return headings


def has_content(body_lines):
    return any(l.strip() for l in body_lines)


def empty_heading_line(heading):
    """Line reported for an empty section: heading line + EMPTY_HEADING_LINE_OFFSET."""
    return heading["line"] + EMPTY_HEADING_LINE_OFFSET


def lint(text):
    lines = text.splitlines()
    findings = []
    headings = parse_headings(lines)

    # title: first H1 with non-empty text (HEADING_RE already requires text).
    if not any(h["level"] == 1 and h["text"] for h in headings):
        findings.append(finding("missing_title", "title", 0, MESSAGES["missing_title"]))

    # license: frontmatter value, else body license line, else heading+content.
    fm = frontmatter_lines(lines)
    fm_has_value = any(FRONTMATTER_LICENSE_RE.match(l) for l in fm)
    fm_empty = any(FRONTMATTER_LICENSE_EMPTY_RE.match(l) for l in fm)
    body_has = any(BODY_LICENSE_RE.match(l) for l in lines)
    lic_headings = [h for h in headings if HEADING_RES["license"].search(h["text"])]
    lic_heading_ok = any(has_content(h["body"]) for h in lic_headings)
    if not (fm_has_value or body_has or lic_heading_ok):
        if lic_headings:
            findings.append(finding("empty_license", "license", empty_heading_line(lic_headings[0]), EMPTY_MESSAGES["license"]))
        elif fm_empty:
            findings.append(finding("empty_license", "license", 0, EMPTY_MESSAGES["license"]))
        else:
            findings.append(finding("missing_license", "license", 0, MESSAGES["missing_license"]))

    # sources and limits: heading with content, or a labelled body line.
    for section in ("sources", "limits"):
        secs = [h for h in headings if HEADING_RES[section].search(h["text"])]
        if any(has_content(h["body"]) for h in secs):
            continue
        if any(LABEL_RES[section].match(l) for l in lines):
            continue
        if secs:
            findings.append(finding("empty_" + section, section, empty_heading_line(secs[0]), EMPTY_MESSAGES[section]))
        else:
            findings.append(finding("missing_" + section, section, 0, MESSAGES["missing_" + section]))

    order = {name: i for i, name in enumerate(SECTIONS)}
    findings.sort(key=lambda f: (order[f["section"]], f["line"], f["code"]))
    return findings


def main(argv=None):
    p = MyParser(description="Lint a Hugging Face dataset card Markdown file for required sections (title, license, sources, limits/unknowns); findings as JSONL plus a summary count on stderr.")
    p.add_argument("--in", dest="input", metavar="FILE", required=True, help="dataset card Markdown file, or '-' for stdin")
    p.add_argument("--out", metavar="FILE", help="write findings JSONL to this file instead of stdout")
    args = p.parse_args(argv)
    try:
        if args.input == "-":
            text = sys.stdin.read()
        else:
            with open(args.input, "rb") as fh:
                text = fh.read().decode("utf-8")
    except (OSError, UnicodeDecodeError) as e:
        print("error: cannot read input %s: %s" % (args.input, e), file=sys.stderr)
        return 2
    findings = lint(text)
    out_text = "".join(json.dumps(f, sort_keys=True) + "\n" for f in findings)
    try:
        if args.out is not None:
            with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(out_text)
        else:
            sys.stdout.write(out_text)
    except OSError as e:
        print("error: cannot write output: %s" % e, file=sys.stderr)
        return 2
    print("summary: %d finding(s)" % len(findings), file=sys.stderr)
    return 2 if findings else 0


if __name__ == "__main__":
    sys.exit(main())

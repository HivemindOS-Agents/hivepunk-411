"""Report <a> tags missing href or with an empty href.

Uses only the Python standard library (html.parser). The input HTML is
treated as data to inspect, never as code to run. No network access.
"""
import argparse
import sys
from html.parser import HTMLParser
from pathlib import Path


class AnchorParser(HTMLParser):
    """Collect findings for <a> tags without a usable href."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.findings = []
        self.anchor_count = 0

    def handle_starttag(self, tag, attrs):
        if tag.lower() != "a":
            return
        self.anchor_count += 1
        href_value = None
        href_seen = False
        for name, value in attrs:
            if name.lower() == "href":
                href_seen = True
                href_value = value
                break
        line, _col = self.getpos()
        if not href_seen:
            self.findings.append({"line": line, "kind": "missing", "href": None})
        elif href_value is None or href_value.strip() == "":
            self.findings.append({"line": line, "kind": "empty", "href": href_value})


def check_text(text):
    """Return (findings, anchor_count) for an HTML string."""
    parser = AnchorParser()
    parser.feed(text)
    parser.close()
    return parser.findings, parser.anchor_count


def format_report(findings, anchor_count):
    lines = []
    for item in findings:
        if item["kind"] == "missing":
            lines.append(f"line {item['line']}: <a> missing href")
        else:
            lines.append(f"line {item['line']}: <a> empty href")
    if not findings:
        lines.append(f"OK: all {anchor_count} anchor(s) have a non-empty href")
    return "\n".join(lines) + "\n"


def build_parser():
    parser = argparse.ArgumentParser(description="Report <a> tags missing or with empty href.")
    parser.add_argument("--input", required=True, help="HTML file to check")
    parser.add_argument("--out", default=None, help="optional output file (default: stdout)")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        text = Path(args.input).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"error: cannot read {args.input}: {exc}", file=sys.stderr)
        return 2
    findings, anchor_count = check_text(text)
    report = format_report(findings, anchor_count)
    if args.out:
        try:
            Path(args.out).write_text(report, encoding="utf-8")
        except OSError as exc:
            print(f"error: cannot write {args.out}: {exc}", file=sys.stderr)
            return 2
    else:
        sys.stdout.write(report)
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())

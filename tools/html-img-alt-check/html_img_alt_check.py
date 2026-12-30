"""Report <img> tags that lack a non-empty alt attribute."""
import argparse
import sys
from html.parser import HTMLParser


class _Finder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.total = 0
        self.problems = []

    def _check(self, tag, attrs):
        if tag != "img":
            return
        self.total += 1
        d = {}
        for k, v in attrs:
            if k not in d:
                d[k] = v
        alt = d.get("alt")
        line, col = self.getpos()
        if alt is None:
            self.problems.append((line, col, "missing alt", d.get("src") or ""))
        elif not alt.strip():
            self.problems.append((line, col, "empty alt", d.get("src") or ""))

    def handle_starttag(self, tag, attrs):
        self._check(tag, attrs)

    def handle_startendtag(self, tag, attrs):
        self._check(tag, attrs)


def check_html(text):
    """Return (total_imgs, [(line, col, reason, src)])."""
    p = _Finder()
    p.feed(text)
    p.close()
    return p.total, p.problems


def format_report(total, problems):
    lines = ["img tags: %d, problems: %d" % (total, len(problems))]
    for line, col, reason, src in problems:
        lines.append("line %d col %d: %s (src=%s)" % (line, col, reason, src))
    return "\n".join(lines) + "\n"


def run(input_path, out_path=None):
    """Return exit code: 0 ok, 1 problems, 2 unreadable file."""
    try:
        with open(input_path, "r", encoding="utf-8") as f:
            text = f.read()
    except (OSError, UnicodeDecodeError) as e:
        sys.stderr.write("cannot read %s: %s\n" % (input_path, e))
        return 2
    total, problems = check_html(text)
    report = format_report(total, problems)
    if out_path:
        try:
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(report)
        except OSError as e:
            sys.stderr.write("cannot write %s: %s\n" % (out_path, e))
            return 2
    else:
        sys.stdout.write(report)
    return 1 if problems else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Report img tags missing non-empty alt.")
    ap.add_argument("--input", required=True)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    return run(a.input, a.out)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

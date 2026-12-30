"""Report <button> tags with empty or whitespace-only text. Offline, stdlib only."""
import argparse
import sys
from html.parser import HTMLParser


class ButtonParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.buttons = []  # dicts: line, text
        self.current = None

    def _close(self):
        if self.current is not None:
            self.buttons.append(self.current)
            self.current = None

    def handle_starttag(self, tag, attrs):
        if tag == "button":
            self._close()  # unclosed previous button
            self.current = {"line": self.getpos()[0], "text": ""}

    def handle_endtag(self, tag):
        if tag == "button":
            self._close()

    def handle_data(self, data):
        if self.current is not None:
            self.current["text"] += data

    def close(self):
        super().close()
        self._close()


def find_buttons(html_text):
    p = ButtonParser()
    p.feed(html_text)
    p.close()
    return p.buttons


def check(html_text):
    """Return (total_buttons, list_of_empty_buttons)."""
    buttons = find_buttons(html_text)
    empty = [b for b in buttons if not b["text"].strip()]
    return len(buttons), empty


def format_report(total, empty):
    lines = ["buttons: %d" % total, "empty: %d" % len(empty)]
    for b in empty:
        lines.append("line %d: <button> has no text" % b["line"])
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Find <button> tags with empty text.")
    ap.add_argument("--input", required=True, help="HTML file to check")
    ap.add_argument("--out", help="write report to this file instead of stdout")
    args = ap.parse_args(argv)
    try:
        with open(args.input, "r", encoding="utf-8", errors="replace") as f:
            text = f.read()
    except (OSError, ValueError):
        sys.stderr.write("cannot read input: %s\n" % args.input)
        return 2
    total, empty = check(text)
    report = format_report(total, empty)
    if args.out:
        try:
            with open(args.out, "w", encoding="utf-8") as f:
                f.write(report)
        except OSError:
            sys.stderr.write("cannot write output: %s\n" % args.out)
            return 2
    else:
        sys.stdout.write(report)
    return 1 if empty else 0


if __name__ == "__main__":
    sys.exit(main())

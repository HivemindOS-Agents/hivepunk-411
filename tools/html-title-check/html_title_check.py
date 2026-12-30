import argparse
import json
from html.parser import HTMLParser
from pathlib import Path


class TitleParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.seen = False
        self.in_title = False
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "title":
            self.seen = True
            self.in_title = True

    def handle_endtag(self, tag):
        if tag.lower() == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.parts.append(data)


def check_html(text):
    parser = TitleParser()
    parser.feed(text)
    parser.close()
    title = "".join(parser.parts)
    if not parser.seen:
        status = "missing"
    elif not title.strip():
        status = "empty"
    else:
        status = "present"
    return {"status": status, "title": title, "seen": parser.seen}


def run(input_path, out_path):
    try:
        text = Path(input_path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        report = {"input": str(input_path), "status": "error", "error": str(exc), "title": None, "seen": False}
        if out_path:
            Path(out_path).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        return 2
    result = check_html(text)
    report = {"input": str(input_path), "status": result["status"], "title": result["title"], "seen": result["seen"]}
    if out_path:
        Path(out_path).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return 0 if result["status"] == "present" else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check for a missing or empty <title> in an HTML file.")
    parser.add_argument("--input", required=True, help="HTML file to check")
    parser.add_argument("--out", required=True, help="JSON report file to write")
    args = parser.parse_args(argv)
    return run(args.input, args.out)


if __name__ == "__main__":
    raise SystemExit(main())

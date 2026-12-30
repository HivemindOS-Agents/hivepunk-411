import argparse
import sys
from html.parser import HTMLParser
from pathlib import Path


class LangParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.found = False
        self.html_line = 0
        self.lang = None

    def handle_starttag(self, tag, attrs):
        if tag == "html" and not self.found:
            self.found = True
            self.html_line = self.getpos()[0]
            for name, value in attrs:
                if name == "lang":
                    self.lang = value
                    break


def analyze(text):
    parser = LangParser()
    parser.feed(text)
    parser.close()
    if not parser.found:
        return False, ["no <html> tag found"]
    if parser.lang is None:
        return False, ["line " + str(parser.html_line) + ": <html> missing lang attribute"]
    if parser.lang.strip() == "":
        return False, ["line " + str(parser.html_line) + ": <html> lang attribute is empty"]
    return True, ["line " + str(parser.html_line) + ": <html lang=\"" + parser.lang + "\"> present"]


def run(input_path, out_path):
    try:
        text = Path(input_path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        message = "error: cannot read input file: " + str(exc)
        if out_path:
            try:
                Path(out_path).write_text(message + "\n", encoding="utf-8")
            except OSError:
                pass
        return 2
    ok, lines = analyze(text)
    report = "\n".join(lines) + "\n"
    if out_path:
        try:
            Path(out_path).write_text(report, encoding="utf-8")
        except OSError as exc:
            sys.stderr.write("error: cannot write output file: " + str(exc) + "\n")
            return 2
    else:
        sys.stdout.write(report)
    return 0 if ok else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check that an HTML file has an <html> tag with a non-empty lang attribute.")
    parser.add_argument("--input", required=True, help="input HTML file")
    parser.add_argument("--out", required=True, help="output report file")
    args = parser.parse_args(argv)
    return run(args.input, args.out)


if __name__ == "__main__":
    sys.exit(main())

"""Self-test for html_anchor_href_check. Run alone from this folder."""
import sys
import tempfile
from pathlib import Path

import html_anchor_href_check
from html_anchor_href_check import check_text, main


def expect(condition, message):
    if not condition:
        print(f"FAIL: {message}")
        sys.exit(1)
    print(f"ok: {message}")


def run_main_on(tmp, name, text):
    src = Path(tmp) / name
    src.write_text(text, encoding="utf-8")
    out = Path(tmp) / f"{name}.txt"
    code = main(["--input", str(src), "--out", str(out)])
    return code, out.read_text(encoding="utf-8")


def main_test():
    # Present href: no findings.
    findings, count = check_text('<a href="https://example.com">x</a>')
    expect(findings == [] and count == 1, "present href has no findings")

    # Missing href.
    findings, count = check_text("<a>text</a>")
    expect(len(findings) == 1 and findings[0]["kind"] == "missing", "missing href reported")
    expect(findings[0]["line"] == 1, "missing href line number is 1")

    # Empty and whitespace-only href.
    findings, count = check_text('<a href="">x</a>\n<a href="   ">y</a>')
    expect(len(findings) == 2 and count == 2, "empty hrefs reported")
    expect(findings[0]["kind"] == "empty" and findings[1]["kind"] == "empty", "empty href kinds")
    expect(findings[1]["line"] == 2, "empty href line number is 2")

    # Valueless href counts as empty.
    findings, _count = check_text("<a href>x</a>")
    expect(len(findings) == 1 and findings[0]["kind"] == "empty", "valueless href reported as empty")

    # No anchors: no findings.
    findings, count = check_text("<p>hello</p>")
    expect(findings == [] and count == 0, "no-anchor file has no findings")

    # Non-anchor tags with href-like attributes are ignored.
    findings, count = check_text('<link href="x.css"><img src="x.png">')
    expect(findings == [] and count == 0, "non-anchor tags ignored")

    with tempfile.TemporaryDirectory() as tmp:
        code, report = run_main_on(tmp, "good.html", '<a href="/a">a</a>')
        expect(code == 0, "CLI present href exits 0")
        expect("OK:" in report, "CLI present href report says OK")

        code, report = run_main_on(tmp, "bad.html", "<a>a</a>\n<a href=\"\">b</a>")
        expect(code == 1, "CLI missing/empty href exits 1")
        expect("missing href" in report and "empty href" in report, "CLI report names both kinds")

        code, report = run_main_on(tmp, "plain.html", "<p>no anchors</p>")
        expect(code == 0, "CLI no-anchor exits 0")

        missing = Path(tmp) / "does_not_exist.html"
        code = main(["--input", str(missing)])
        expect(code == 2, "CLI missing file exits 2")

    print("all checks passed")


if __name__ == "__main__":
    main_test()

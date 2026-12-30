import json
import tempfile
from pathlib import Path

import html_title_check


def write_and_run(tmp, name, text):
    src = Path(tmp) / name
    out = Path(tmp) / (name + ".json")
    src.write_text(text, encoding="utf-8")
    code = html_title_check.run(str(src), str(out))
    report = json.loads(out.read_text(encoding="utf-8"))
    return code, report


def main():
    with tempfile.TemporaryDirectory() as tmp:
        # Present
        code, report = write_and_run(tmp, "present.html", "<html><head><title>Hello World</title></head><body>x</body></html>")
        assert code == 0, code
        assert report["status"] == "present", report
        assert report["title"] == "Hello World", report

        # Missing: <html>/<head> present but no <title>
        code, report = write_and_run(tmp, "missing.html", "<html><head></head><body>x</body></html>")
        assert code == 1, code
        assert report["status"] == "missing", report
        assert report["seen"] is False, report

        # Empty title
        code, report = write_and_run(tmp, "empty.html", "<html><head><title></title></head><body>x</body></html>")
        assert code == 1, code
        assert report["status"] == "empty", report
        assert report["seen"] is True, report

        # Whitespace-only title
        result = html_title_check.check_html("<html><head><title> \n\t </title></head></html>")
        assert result["status"] == "empty", result

        # No title / no html at all
        result = html_title_check.check_html("<p>just a paragraph</p>")
        assert result["status"] == "missing", result
        assert result["seen"] is False, result

        # Missing file -> exit 2
        missing = Path(tmp) / "does-not-exist.html"
        out = Path(tmp) / "missing-file.json"
        code = html_title_check.run(str(missing), str(out))
        assert code == 2, code
        report = json.loads(out.read_text(encoding="utf-8"))
        assert report["status"] == "error", report

        # main() wiring
        src = Path(tmp) / "via-main.html"
        out = Path(tmp) / "via-main.json"
        src.write_text("<title>Via Main</title>", encoding="utf-8")
        assert html_title_check.main(["--input", str(src), "--out", str(out)]) == 0

    print("self_test ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

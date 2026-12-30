import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import html_lang_check


def check(condition, label):
    if not condition:
        sys.stderr.write("FAIL: " + label + "\n")
        sys.exit(1)
    sys.stdout.write("ok: " + label + "\n")


def main():
    ok, lines = html_lang_check.analyze('<html lang="en"><head></head><body>x</body></html>')
    check(ok is True and "present" in lines[0], "present lang")
    ok, lines = html_lang_check.analyze('<html lang="fr">x</html>')
    check(ok is True, "present lang fr")
    ok, lines = html_lang_check.analyze('<html><body>x</body></html>')
    check(ok is False and "missing lang" in lines[0], "missing lang")
    ok, lines = html_lang_check.analyze('<html lang=""><body>x</body></html>')
    check(ok is False and "empty" in lines[0], "empty lang")
    ok, lines = html_lang_check.analyze('<html lang="   "><body>x</body></html>')
    check(ok is False and "empty" in lines[0], "whitespace lang")
    ok, lines = html_lang_check.analyze('<div><p>no html here</p></div>')
    check(ok is False and "no <html> tag" in lines[0], "no html tag")
    ok, lines = html_lang_check.analyze('plain text, no tags')
    check(ok is False, "no html in plain text")
    ok, lines = html_lang_check.analyze('<!DOCTYPE html>\n<html lang="en">x</html>')
    check(ok is True and lines[0].startswith("line 2:"), "line number reported")
    ok, lines = html_lang_check.analyze('<HTML LANG="en">x</HTML>')
    check(ok is True, "uppercase tag and attribute")

    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        good = root / "good.html"
        good.write_text('<html lang="en">x</html>', encoding="utf-8")
        out = root / "out.txt"
        code = html_lang_check.run(str(good), str(out))
        check(code == 0, "run good exits 0")
        check("present" in out.read_text(encoding="utf-8"), "run good report")

        bad = root / "bad.html"
        bad.write_text('<html>x</html>', encoding="utf-8")
        code = html_lang_check.run(str(bad), str(out))
        check(code == 1, "run missing lang exits 1")
        check("missing lang" in out.read_text(encoding="utf-8"), "run missing lang report")

        empty = root / "empty.html"
        empty.write_text('<html lang="">x</html>', encoding="utf-8")
        code = html_lang_check.run(str(empty), str(out))
        check(code == 1, "run empty lang exits 1")

        nohtml = root / "nohtml.html"
        nohtml.write_text('<body>x</body>', encoding="utf-8")
        code = html_lang_check.run(str(nohtml), str(out))
        check(code == 1, "run no-html exits 1")
        check("no <html> tag" in out.read_text(encoding="utf-8"), "run no-html report")

        missing_out = root / "missing_out.txt"
        code = html_lang_check.run(str(root / "does-not-exist.html"), str(missing_out))
        check(code == 2, "run missing file exits 2")
        check("error" in missing_out.read_text(encoding="utf-8"), "run missing file report")

    sys.stdout.write("all checks passed\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

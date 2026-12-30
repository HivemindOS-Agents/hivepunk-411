import tempfile
from os.path import join

import html_img_alt_check as t


def main():
    # present
    total, probs = t.check_html('<p><img src="a.png" alt="A cat"><img src="b.png" alt="x"/></p>')
    assert total == 2 and probs == [], (total, probs)
    # missing
    total, probs = t.check_html('<img src="a.png">\n<img src="b.png" alt="ok">')
    assert total == 2 and len(probs) == 1
    assert probs[0][0] == 1 and probs[0][2] == "missing alt" and probs[0][3] == "a.png"
    # empty / whitespace alt, uppercase tag
    total, probs = t.check_html('<IMG src="c.png" alt="">\n<img src="d.png" alt="  ">')
    assert total == 2 and len(probs) == 2
    assert all(p[2] == "empty alt" for p in probs)
    assert probs[1][0] == 2
    # no img
    total, probs = t.check_html("<p>hello</p>")
    assert total == 0 and probs == []

    with tempfile.TemporaryDirectory() as d:
        good = join(d, "good.html")
        bad = join(d, "bad.html")
        none = join(d, "none.html")
        out = join(d, "r.txt")
        with open(good, "w", encoding="utf-8") as f:
            f.write('<img src="a" alt="hi">')
        with open(bad, "w", encoding="utf-8") as f:
            f.write('<img src="a">')
        with open(none, "w", encoding="utf-8") as f:
            f.write("<p>x</p>")
        assert t.run(good) == 0
        assert t.run(none) == 0
        assert t.run(bad, out) == 1
        with open(out, encoding="utf-8") as f:
            rep = f.read()
        assert "missing alt" in rep and "problems: 1" in rep
        assert t.run(join(d, "nope.html")) == 2
        assert t.main(["--input", good]) == 0
    print("all checks passed")


main()

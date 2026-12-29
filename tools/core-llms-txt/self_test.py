"""Self-test: imports the tool, runs unit fixtures and data.jsonl checks."""
import hashlib
import json
import re
import sys
from pathlib import Path

import core_llms_txt

GOOD = "# Example\n\n> Summary here.\n\n## Docs\n\n- [Guide](https://example.com/guide)\n"
BAD = "no title\n## Empty\n"


def check(cond, label):
    if not cond:
        print("FAIL: " + label)
        sys.exit(1)
    print("ok: " + label)


def main():
    good = core_llms_txt.check_llms_txt(GOOD)
    check(good["ok"] is True, "good fixture passes")
    check(good["stats"] == {"lines": 7, "sections": 1, "links": 1}, "good fixture stats")
    bad = core_llms_txt.check_llms_txt(BAD)
    check(bad["ok"] is False, "bad fixture fails")
    codes = [f["code"] for f in bad["findings"]]
    check("title" in codes and "summary" in codes, "bad fixture findings")
    empty = core_llms_txt.check_llms_txt("")
    check(empty["ok"] is False and empty["findings"][0]["code"] == "empty", "empty fixture")
    check(core_llms_txt.is_http_url("https://example.com/x") is True, "https url ok")
    check(core_llms_txt.is_http_url("ftp://example.com") is False, "ftp url rejected")
    check(core_llms_txt.is_http_url("") is False, "empty url rejected")
    mixed = core_llms_txt.check_llms_txt("# T\n\n> S\n\n## A\n\n- [](https://example.com) and [x](not-a-url)\n")
    check(mixed["ok"] is False, "bad links fail")
    rows_result = core_llms_txt.check_rows([{"source": "https://example.com/a", "text": GOOD}, {"url": "https://example.com/b", "content": BAD}])
    check(rows_result[0]["ok"] is True and rows_result[1]["ok"] is False, "check_rows")

    here = Path(__file__).resolve().parent
    data_path = here.joinpath("data.jsonl")
    check(data_path.is_file(), "data.jsonl supplied in folder")
    raw = data_path.read_bytes()
    rows = []
    for line in raw.decode("utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    check(len(rows) >= 10, "at least 10 rows")
    distinct = set()
    for r in rows:
        distinct.add(json.dumps(r, sort_keys=True, ensure_ascii=False))
    check(len(distinct) >= 10, "at least 10 distinct rows")
    check(len(distinct) == len(rows), "all rows distinct")
    for r in rows:
        check(isinstance(r, dict), "row is object")
        src = core_llms_txt.row_source(r)
        check(core_llms_txt.is_http_url(src), "row has source URL: " + src[:60])
    checked = core_llms_txt.check_rows(rows)
    check(len(checked) == len(rows), "checker ran on every data row")
    with_text = [c for c in checked if c.get("findings") is not None]
    check(len(with_text) >= 1, "checker produced findings field")

    readme = here.joinpath("README.md").read_text(encoding="utf-8")
    m = re.search(r"data\.jsonl SHA-256: (0x[0-9a-fA-F]{64})", readme)
    check(m is not None, "README has data.jsonl SHA-256 line")
    digest = "0x" + hashlib.sha256(raw).hexdigest()
    if m.group(1).lower() != "0x" + "0" * 64:
        check(m.group(1).lower() == digest, "data.jsonl bytes match README hash")
    else:
        print("ok: README hash is placeholder; format verified only")
    print("all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())

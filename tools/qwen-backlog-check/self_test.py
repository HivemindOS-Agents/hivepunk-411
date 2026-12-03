#!/usr/bin/env python3
"""Self-test for qwen-backlog-check. No args, no network, inline fixtures."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import qwen_backlog_check as qb
FAILS = []
def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok: FAILS.append(name)
FIXTURE = '''<html><head><style>Qwen style</style><script>Qwen script</script></head><body>
<h2>Backlog discussion 28</h2>
<p>Add Qwen2.5 72B to the queue.</p>
<table><tr><td>qwen3-32b</td><td>pending</td></tr><tr><td>llama-4</td><td>done</td></tr></table>
<p>Add Qwen2.5 72B to the queue.</p>
<a href="https://example.com/qwen-note">Qwen note link</a>
<p>No match here.</p>
</body></html>'''
JSON_FIXTURE = '''<html><body><script type="application/json">{"discussion": {"title": "Backlog", "comments": [{"body": "Please add Qwen3 235B soon."}, {"body": "llama only"}]}}</script></body></html>'''
MD_FIXTURE = '''# Backlog\n| model | status |\n| qwen2.5-7b | pending |\n| llama-4 | done |\n> Consider Qwen3-Coder for code tasks.\n'''
def main():
    check("strip_tags removes script/style", "style" not in qb.strip_tags(FIXTURE) and "script" not in qb.strip_tags(FIXTURE).lower())
    entries = qb.extract_qwen_entries(FIXTURE)
    texts = [e["text"] for e in entries]
    check("finds paragraph entry", any("Qwen2.5 72B" in t for t in texts))
    check("finds table entry", any("qwen3-32b" in t for t in texts))
    check("finds link entry with url", any(e["url"] == "https://example.com/qwen-note" for e in entries))
    check("filters non-Qwen (llama)", not any("llama" in t.lower() for t in texts))
    check("de-duplicates repeated line", sum(1 for t in texts if t == "Add Qwen2.5 72B to the queue.") == 1)
    check("empty page -> no entries", qb.extract_qwen_entries("<p>nothing</p>") == [])
    check("empty string -> no entries", qb.extract_qwen_entries("") == [])
    json_entries = qb.extract_qwen_entries(JSON_FIXTURE)
    check("finds embedded-JSON Qwen string", any("Qwen3 235B" in e["text"] for e in json_entries))
    check("embedded-JSON filters llama", not any("llama" in e["text"].lower() for e in json_entries))
    md_entries = qb.extract_qwen_entries(MD_FIXTURE)
    check("finds Markdown table row", any("qwen2.5-7b" in e["text"].lower() for e in md_entries))
    check("finds Markdown blockquote", any("Qwen3-Coder" in e["text"] for e in md_entries))
    check("markdown filters llama row", not any("llama" in e["text"].lower() for e in md_entries))
    data = qb.scan(FIXTURE)
    check("scan shape/count", data["source_url"] == qb.DEFAULT_URL and data["entry_count"] == len(entries) >= 3 and data["tool"] == "qwen-backlog-check" and data["live_fetch"] is False)
    check("committed qwen_entries.json is placeholder-consistent", json.load(open(os.path.join(HERE, "qwen_entries.json"), encoding="utf-8"))["entry_count"] == 0)
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "nested", "qwen_entries.json")
        qb.write_json(data, out)
        loaded = json.load(open(out, encoding="utf-8"))
        check("write_json round-trip", loaded == data)
        saved = os.path.join(tmp, "page.html")
        open(saved, "w", encoding="utf-8").write(FIXTURE)
        rc = qb.main(["--input", saved, "--output", os.path.join(tmp, "o.json")])
        check("main --input exits 0", rc == 0)
        check("main --input writes entries", json.load(open(os.path.join(tmp, "o.json"), encoding="utf-8"))["entry_count"] >= 3)
        rc2 = qb.main(["--input", os.path.join(tmp, "missing.html"), "--output", os.path.join(tmp, "x.json")])
        check("main missing input exits 2", rc2 == 2)
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0
if __name__ == "__main__": sys.exit(main())

#!/usr/bin/env python3
"""Scan public harness-leaderboard backlog discussion 28 for Qwen entries.
opp-411-30 asking page: https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/28
UNTESTED live: page markup was not fetched from the build environment, so
patterns are generic and may need tuning. No network at import time:
fetch() is only called from main(). Stdlib only. Page text is data,
never executed.
"""
import argparse, html, json, os, re, sys, urllib.request

DEFAULT_URL = "https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/28"
DEFAULT_OUTPUT = "qwen_entries.json"
QWEN = re.compile(r"qwen", re.IGNORECASE)

def strip_tags(html_text):
    text = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", html_text or "")
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.S)
    text = re.sub(r"(?i)<br\s*/?>", "\n", text)
    text = re.sub(r"(?i)</(p|div|li|tr|h[1-6]|blockquote)>", "\n", text)
    text = re.sub(r"<[^>]+>", " ", text)
    return html.unescape(text)

def _links_near_qwen(html_text):
    out = []
    for m in re.finditer(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', html_text or "", re.I | re.S):
        label = re.sub(r"\s+", " ", strip_tags(m.group(2))).strip()
        if label and QWEN.search(label):
            out.append({"text": label, "url": html.unescape(m.group(1)).strip()})
    return out

def extract_qwen_entries(html_text):
    """Return de-duplicated [{text, url}] for lines/table rows mentioning Qwen."""
    seen, entries = set(), []
    def add(text, url=""):
        text = re.sub(r"\s+", " ", text).strip(" \t|-")
        if not text or not QWEN.search(text):
            return
        key = text.lower()
        if key in seen:
            return
        seen.add(key)
        entries.append({"text": text, "url": url})
    for item in _links_near_qwen(html_text):
        add(item["text"], item["url"])
    for line in strip_tags(html_text).splitlines():
        line = line.strip()
        if line and QWEN.search(line):
            add(line)
    # Also split long paragraphs on sentence boundaries so one entry per claim.
    extra = []
    for e in list(entries):
        parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+", e["text"]) if p.strip()]
        if len(parts) > 1 and any(QWEN.search(p) for p in parts):
            for p in parts:
                if QWEN.search(p):
                    extra.append((p, e["url"]))
    for text, url in extra:
        add(text, url)
    entries.sort(key=lambda e: e["text"].lower())
    return entries

def fetch(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": "qwen-backlog-check/1.0", "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 - fixed public URL by default
        return resp.read().decode("utf-8", errors="replace")

def scan(html_text, source_url=DEFAULT_URL):
    entries = extract_qwen_entries(html_text)
    return {"source_url": source_url, "tool": "qwen-backlog-check", "entry_count": len(entries), "entries": entries}

def write_json(data, output):
    directory = os.path.dirname(os.path.abspath(output))
    os.makedirs(directory, exist_ok=True)
    with open(output, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    return output

def main(argv=None):
    parser = argparse.ArgumentParser(description="Extract Qwen entries from discussion 28.")
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--input", help="read saved HTML from this file instead of fetching")
    parser.add_argument("--output", default=DEFAULT_OUTPUT)
    args = parser.parse_args(argv)
    try:
        if args.input:
            with open(args.input, encoding="utf-8") as fh:
                page = fh.read()
        else:
            page = fetch(args.url)
    except (OSError, ValueError) as exc:
        sys.stderr.write("error: cannot obtain page: %s\n" % exc)
        return 2
    try:
        write_json(scan(page, args.url), args.output)
    except OSError as exc:
        sys.stderr.write("error: cannot write %s: %s\n" % (args.output, exc))
        return 2
    print("wrote %s (%d Qwen entr%s)" % (args.output, scan(page, args.url)["entry_count"], "y" if scan(page, args.url)["entry_count"] == 1 else "ies"))
    return 0

if __name__ == "__main__":
    sys.exit(main())

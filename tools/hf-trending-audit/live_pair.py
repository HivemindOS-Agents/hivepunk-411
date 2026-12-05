#!/usr/bin/env python3
"""Live snapshot pair tool for HF trending datasets.

Usage:
  python3 live_pair.py snapshot [--out-dir DIR] [--date YYYY-MM-DD]
  python3 live_pair.py diff BEFORE.jsonl AFTER.jsonl [--out-dir DIR]

snapshot fetches REQUEST_URL once, keeps id, downloads, likes,
trendingScore, lastModified, tags; skips rows with no id or duplicate id;
missing/non-numeric trendingScore is kept as null (not guaranteed present).
Writes header-first snapshot-YYYY-MM-DD.jsonl. Stdlib only.
Input is data, never executed.
"""
import argparse, json, os, re, sys, urllib.request
from datetime import date

REQUEST_URL = "https://huggingface.co/api/datasets?sort=trendingScore"
FIELDS = ["id", "downloads", "likes", "trendingScore", "lastModified", "tags"]
DATE_RE = re.compile(r"(\d{4}-\d{2}-\d{2})")

def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None

def normalize(payload):
    if not isinstance(payload, list):
        raise ValueError("API response must be a JSON array")
    rows, seen = [], set()
    for item in payload:
        if not isinstance(item, dict):
            continue
        rid = item.get("id")
        if not isinstance(rid, str) or not rid.strip() or rid in seen:
            continue
        seen.add(rid)
        rows.append({"id": rid, "downloads": _num(item.get("downloads")), "likes": _num(item.get("likes")), "trendingScore": _num(item.get("trendingScore")), "lastModified": item.get("lastModified") if isinstance(item.get("lastModified"), str) else None, "tags": item.get("tags") if isinstance(item.get("tags"), list) else []})
    return rows

def fetch(url=REQUEST_URL):
    req = urllib.request.Request(url, headers={"User-Agent": "hf-trending-diff/1.0"})
    with urllib.request.urlopen(req) as resp:  # live path, untested offline
        return json.loads(resp.read().decode("utf-8"))

def write_snapshot(rows, path):
    header = {"type": "header", "source": REQUEST_URL, "fields": FIELDS, "row_count": len(rows)}
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(header) + "\n")
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    return header

def _score(row):
    v = row.get("trendingScore")
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else float("-inf")

def read_snapshot(path):
    with open(path, encoding="utf-8") as fh:
        lines = [l for l in fh.read().splitlines() if l.strip()]
    if not lines:
        raise ValueError("empty snapshot: %s" % path)
    header = json.loads(lines[0])
    if not isinstance(header, dict) or header.get("type") != "header":
        raise ValueError("first line must be header")
    if header.get("source") != REQUEST_URL:
        raise ValueError("header source must be exact request URL %r; got %r" % (REQUEST_URL, header.get("source")))
    rows, seen = [], set()
    for line in lines[1:]:
        row = json.loads(line)
        if not isinstance(row, dict) or not row.get("id") or row["id"] in seen:
            raise ValueError("row missing/duplicate id")
        seen.add(row["id"]); rows.append(row)
    if "row_count" in header and header["row_count"] != len(rows):
        raise ValueError("header row_count mismatch")
    ordered = sorted(rows, key=lambda r: (-_score(r), str(r["id"])))
    ranks = {r["id"]: i for i, r in enumerate(ordered, 1)}
    return header, rows, ranks

def _date_from_name(path):
    m = DATE_RE.search(os.path.basename(path))
    if not m:
        raise ValueError("cannot read date from filename: %s" % path)
    return date.fromisoformat(m.group(1))

def _numstr(v):
    return "" if v == float("-inf") else "%g" % v

def render_diff(before_path, after_path, before_rows, after_rows, br, ar):
    b = {r["id"]: r for r in before_rows}; a = {r["id"]: r for r in after_rows}
    new = sorted([a[i] for i in a if i not in b], key=lambda r: ar[r["id"]])
    dropped = sorted([b[i] for i in b if i not in a], key=lambda r: br[r["id"]])
    changed, unchanged = [], []
    for rid in b:
        if rid not in a: continue
        bs, as_ = _score(b[rid]), _score(a[rid])
        # Fix for 'FAIL diff changed count': a null trendingScore is
        # ranked last artificially, so its rank shifts whenever other
        # ids enter/leave. Null->null must stay Unchanged; only a real
        # score change, or a rank change between two real scores, counts.
        rank_changed = br[rid] != ar[rid] and bs != float("-inf") and as_ != float("-inf")
        if bs != as_ or rank_changed: changed.append((rid, br[rid], ar[rid], bs, as_))
        else: unchanged.append(rid)
    changed.sort(key=lambda c: c[2]); unchanged.sort(key=lambda rid: ar[rid])
    L = ["# HF Trending Datasets - Snapshot Diff", "", "Source: `%s`" % REQUEST_URL, "trendingScore may be absent; missing is null and ranked last.", "", "Before: `%s` (%d rows)" % (os.path.basename(before_path), len(before_rows)), "After: `%s` (%d rows)" % (os.path.basename(after_path), len(after_rows)), "", "## New (%d)" % len(new), ""]
    L += ["| Rank | ID | Score |", "|---:|---|---:|"] + ["| %d | %s | %s |" % (ar[r["id"]], r["id"], _numstr(_score(r))) for r in new] if new else ["None."]
    L += ["", "## Dropped (%d)" % len(dropped), ""]
    L += ["| Rank | ID | Score |", "|---:|---|---:|"] + ["| %d | %s | %s |" % (br[r["id"]], r["id"], _numstr(_score(r))) for r in dropped] if dropped else ["None."]
    L += ["", "## Changed (%d)" % len(changed), ""]
    L += ["| ID | Rank before | Rank after | Score before | Score after |", "|---|---:|---:|---:|---:|"] + ["| %s | %d | %d | %s | %s |" % (c[0], c[1], c[2], _numstr(c[3]), _numstr(c[4])) for c in changed] if changed else ["None."]
    L += ["", "## Unchanged (%d)" % len(unchanged), ""] + (["- %s" % r for r in unchanged] if unchanged else ["None."])
    return "\n".join(L) + "\n"

def do_diff(before, after, out_dir):
    d1, d2 = _date_from_name(before), _date_from_name(after)
    if d1 >= d2:
        raise ValueError("snapshot dates must be increasing: %s >= %s" % (d1, d2))
    _, br_rows, br = read_snapshot(before); _, ar_rows, ar = read_snapshot(after)
    text = render_diff(before, after, br_rows, ar_rows, br, ar)
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "diff-%s_to_%s.md" % (d1.isoformat(), d2.isoformat()))
    with open(out, "w", encoding="utf-8", newline="\n") as fh: fh.write(text)
    return out

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__); sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("snapshot"); s.add_argument("--out-dir", default="."); s.add_argument("--date", default=None)
    d = sub.add_parser("diff"); d.add_argument("before"); d.add_argument("after"); d.add_argument("--out-dir", default=".")
    a = p.parse_args(argv)
    try:
        if a.cmd == "snapshot":
            day = a.date or date.today().isoformat(); rows = normalize(fetch())
            os.makedirs(a.out_dir, exist_ok=True); path = os.path.join(a.out_dir, "snapshot-%s.jsonl" % day); write_snapshot(rows, path); print("ok: %d row(s) -> %s" % (len(rows), path))
        else:
            print("ok: wrote %s" % do_diff(a.before, a.after, a.out_dir))
    except (OSError, ValueError) as exc:
        print("error: %s" % exc, file=sys.stderr); return 2
    return 0

if __name__ == "__main__":
    sys.exit(main())

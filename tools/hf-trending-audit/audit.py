#!/usr/bin/env python3
"""License & documentation completeness audit for trending HF datasets.
Stdlib-only. Default: offline sample snapshot beside this file.
With --live: reads the public HF datasets API (data, never executed).
Produces one row per dataset with license/documentation checks.
"""
import argparse, csv, json, os, sys, urllib.request

API_URL = "https://huggingface.co/api/datasets?sort=trendingScore&direction=-1&full=true&limit=100"
DOC_ITEMS = ("license", "description", "task_or_language_tag", "siblings_or_files", "downloads_or_likes_signal")

def _clean_list(v):
    if isinstance(v, list):
        return [str(x).strip() for x in v if str(x).strip()]
    if v:
        return [str(v).strip()]
    return []

def _license_ids(record):
    card = record.get("cardData") if isinstance(record.get("cardData"), dict) else {}
    ids = []
    for key in ("license", "licenses", "license_id"):
        ids += _clean_list(card.get(key))
    ids += _clean_list(record.get("license"))
    # cardData license may be comma/space separated string
    out = []
    for x in ids:
        for part in x.replace(",", " ").split():
            if part not in out:
                out.append(part)
    return out

def audit_record(record):
    rid = record.get("id") or record.get("dataset_name") or ""
    card = record.get("cardData") if isinstance(record.get("cardData"), dict) else {}
    tags = _clean_list(record.get("tags"))
    siblings = record.get("siblings") if isinstance(record.get("siblings"), list) else []
    licenses = _license_ids(record)
    has_license = bool(licenses)
    license_in_card = bool(_clean_list(card.get("license")) or _clean_list(card.get("licenses")))
    description = (record.get("description") or card.get("description") or "").strip() if isinstance(record.get("description") or card.get("description") or "", str) else ""
    has_description = bool(description)
    has_task_tag = any(t.startswith(("task:", "language:", "task_categories:", "language:", "modality:")) or t in ("text", "image", "audio") for t in tags) or bool(card.get("task_categories") or card.get("language"))
    has_files = bool(siblings) or bool(record.get("siblings"))
    signal = (record.get("downloads") or 0) + (record.get("likes") or 0)
    checks = {"license": has_license, "description": has_description, "task_or_language_tag": has_task_tag, "siblings_or_files": has_files, "downloads_or_likes_signal": bool(signal)}
    missing = [k for k in DOC_ITEMS if not checks[k]]
    score = round(100 * sum(1 for v in checks.values() if v) / len(DOC_ITEMS))
    return {"id": rid, "author": record.get("author", ""), "downloads": record.get("downloads", 0), "likes": record.get("likes", 0), "last_modified": record.get("lastModified", ""), "has_license": has_license, "license_ids": ";".join(licenses), "license_documented_in_card": license_in_card, "has_description": has_description, "has_task_or_language_tag": has_task_tag, "has_siblings": has_files, "completeness_score": score, "missing_doc_items": ";".join(missing), "tags": ";".join(tags[:10])}

def load_snapshot(path):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    records = data["datasets"] if isinstance(data, dict) and "datasets" in data else data
    if not isinstance(records, list):
        raise ValueError("input must be a list or object with 'datasets' list")
    return records

def fetch_live(limit=100):
    url = API_URL.replace("limit=100", "limit=%d" % max(1, min(1000, int(limit))))
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "hf-trending-audit/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if not isinstance(data, list):
        raise ValueError("live API did not return a list")
    return data

def audit(records):
    rows = [audit_record(r) for r in records if isinstance(r, dict)]
    rows.sort(key=lambda r: (r["completeness_score"], r["downloads"]), reverse=True)
    return rows

def summarise(rows):
    n = len(rows)
    return {"total": n, "with_license": sum(1 for r in rows if r["has_license"]), "without_license": sum(1 for r in rows if not r["has_license"]), "license_in_card": sum(1 for r in rows if r["license_documented_in_card"]), "avg_score": round(sum(r["completeness_score"] for r in rows) / n, 2) if n else 0.0, "fully_documented": sum(1 for r in rows if r["completeness_score"] == 100)}

def write_outputs(rows, jsonl_path=None, csv_path=None):
    if jsonl_path:
        with open(jsonl_path, "w", encoding="utf-8", newline="\n") as fh:
            for r in rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    if csv_path:
        fields = list(rows[0].keys()) if rows else []
        with open(csv_path, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields); w.writeheader(); w.writerows(rows)
    return rows

def main(argv=None):
    here = os.path.dirname(os.path.abspath(__file__))
    p = argparse.ArgumentParser(description="Audit HF trending datasets for license/documentation completeness.")
    p.add_argument("input", nargs="?", default=os.path.join(here, "sample_trending.json"))
    p.add_argument("--live", action="store_true", help="fetch live public API instead of local snapshot")
    p.add_argument("--limit", type=int, default=100)
    p.add_argument("--jsonl", default=os.path.join(here, "rows.jsonl"))
    p.add_argument("--csv", default=os.path.join(here, "rows.csv"))
    args = p.parse_args(argv)
    try:
        records = fetch_live(args.limit) if args.live else load_snapshot(args.input)
        rows = audit(records); write_outputs(rows, args.jsonl or None, args.csv or None)
    except (OSError, ValueError) as exc:
        sys.stderr.write("error: %s\n" % exc); return 2
    s = summarise(rows)
    print("rows=%d with_license=%d without_license=%d avg_score=%s" % (s["total"], s["with_license"], s["without_license"], s["avg_score"]))
    return 0

if __name__ == "__main__":
    sys.exit(main())

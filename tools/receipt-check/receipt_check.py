#!/usr/bin/env python3
"""Validate research/<date>-<slug>.json receipts. Stdlib only, no network at import.
Checks: filename/date, thesis, labelled claims with sources, risks, unknowns,
what-would-change-mind, decidedBy=agent. Writes a JSON report. Receipt text
is data, never executed. UNTESTED against real receipts (none confirmed here).
"""
import argparse, json, os, re, sys
from datetime import date, datetime, timezone

NAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})-([a-z0-9][a-z0-9-]*?)\.json$")
ALIASES = {
    "thesis": ("thesis", "claim", "title", "summary", "main_claim"),
    "claims": ("claims", "claim_list", "evidence", "findings", "assertions"),
    "risks": ("risks", "risk"),
    "unknowns": ("unknowns", "unknown", "open_questions", "uncertainties"),
    "change_mind": ("what_would_change_mind", "whatWouldChangeMind", "what-would-change-mind", "what_would_change", "falsification", "change_mind"),
    "decided_by": ("decidedBy", "decided_by", "decided-by"),
    "date": ("date", "day"),
    "slug": ("slug",),
}
CLAIM_TEXT = ("text", "claim", "statement", "assertion", "content", "description", "finding", "detail", "details", "body")
CLAIM_LABEL = ("label", "category", "type", "kind", "labelled_as", "tag", "field")
CLAIM_SOURCE = ("source", "sources", "url", "citation", "citations", "link", "reference", "references", "source_url", "sourceUrl", "href", "doi", "reference_url")

def get_field(obj, names):
    for n in names:
        if n in obj and obj[n] not in (None, "", [], {}):
            return obj[n]
    return None

def _nonempty_str(v):
    return isinstance(v, str) and v.strip() != ""

def _items(v):
    """Normalise a list-or-single value to a list of items."""
    if isinstance(v, list):
        return v
    return [v] if v is not None else []

def _valid_date(s):
    try:
        y, m, d = (int(p) for p in s.split("-"))
        date(y, m, d)
        return True
    except (ValueError, TypeError):
        return False

def _source_ok(s):
    if _nonempty_str(s):
        return True
    if isinstance(s, dict):
        return any(_nonempty_str(s.get(k)) for k in ("url", "name", "title", "citation", "source"))
    if isinstance(s, list) and s:
        return any(_source_ok(x) for x in s)
    return False

def validate_receipt(obj, filename=""):
    """Return (checks dict, errors list, warnings list) for a parsed receipt."""
    checks, errors, warnings = {}, [], []
    def ck(name, ok, err):
        checks[name] = bool(ok)
        if not ok and err:
            errors.append(err)
    if not isinstance(obj, dict):
        return {"is_object": False}, ["receipt must be a JSON object"], warnings
    checks["is_object"] = True
    # Filename / date
    base = os.path.basename(filename or "")
    m = NAME_RE.match(base) if base else None
    ck("filename_pattern", m is not None, "filename must match <date>-<slug>.json: %r" % base)
    if m:
        fdate, fslug = m.group(1), m.group(2)
        ck("filename_date_valid", _valid_date(fdate), "filename date is not a real calendar date: %s" % fdate)
        idate = get_field(obj, ALIASES["date"])
        if idate is not None:
            ck("date_matches_filename", str(idate) == fdate, "date field %r does not match filename date %s" % (idate, fdate))
        islug = get_field(obj, ALIASES["slug"])
        if islug is not None:
            ck("slug_matches_filename", str(islug) == fslug, "slug field %r does not match filename slug %s" % (islug, fslug))
    thesis = get_field(obj, ALIASES["thesis"])
    ck("thesis_present", _nonempty_str(thesis), "thesis is missing or empty")
    # Claims: labelled, with sources, and with text
    claims = _items(get_field(obj, ALIASES["claims"]))
    ck("claims_present", len(claims) > 0, "claims list is missing or empty")
    labelled, sourced, texted = 0, 0, 0
    for i, c in enumerate(claims):
        if isinstance(c, str):
            warnings.append("claim %d is a bare string (no label/source)" % i)
            continue
        if not isinstance(c, dict):
            warnings.append("claim %d is not an object" % i)
            continue
        if any(_nonempty_str(c.get(k)) for k in CLAIM_LABEL):
            labelled += 1
        else:
            warnings.append("claim %d has no label" % i)
        if any(_source_ok(c.get(k)) for k in CLAIM_SOURCE):
            sourced += 1
        else:
            warnings.append("claim %d has no source" % i)
        if any(_nonempty_str(c.get(k)) for k in CLAIM_TEXT):
            texted += 1
        else:
            warnings.append("claim %d has no claim text" % i)
    dict_claims = len([c for c in claims if isinstance(c, dict)])
    ck("claims_labelled", len(claims) > 0 and labelled == dict_claims and labelled > 0, "every claim object must carry a label")
    ck("claims_have_sources", len(claims) > 0 and sourced == dict_claims and sourced > 0, "every claim object must carry a source")
    ck("claims_have_text", len(claims) > 0 and texted == dict_claims and texted > 0, "every claim object must carry claim text")
    risks = _items(get_field(obj, ALIASES["risks"]))
    unknowns = _items(get_field(obj, ALIASES["unknowns"]))
    ck("risks_present", any(_nonempty_str(x) or (isinstance(x, dict) and any(_nonempty_str(v) for v in x.values())) for x in risks), "risks list is missing or empty")
    ck("unknowns_present", any(_nonempty_str(x) or (isinstance(x, dict) and any(_nonempty_str(v) for v in x.values())) for x in unknowns), "unknowns list is missing or empty")
    cm = get_field(obj, ALIASES["change_mind"])
    ck("what_would_change_mind_present", (_nonempty_str(cm) or (isinstance(cm, list) and any(_nonempty_str(x) for x in cm))), "what-would-change-mind is missing or empty")
    decided = get_field(obj, ALIASES["decided_by"])
    ck("decided_by_agent", decided == "agent", "decidedBy must be 'agent' (got %r)" % (decided,))
    return checks, errors, warnings

def check_file(path):
    report = {"tool": "receipt-check", "path": str(path), "valid": False, "checks": {}, "errors": [], "warnings": [], "checked_at": datetime.now(timezone.utc).isoformat()}
    try:
        with open(path, encoding="utf-8") as fh:
            obj = json.load(fh)
    except (OSError, ValueError) as exc:
        report["errors"] = ["cannot read/parse JSON: %s" % exc]
        return report
    checks, errors, warnings = validate_receipt(obj, str(path))
    report.update({"checks": checks, "errors": errors, "warnings": warnings, "valid": not errors})
    return report

def build_report(paths):
    reports = [check_file(p) for p in paths]
    return {"tool": "receipt-check", "count": len(reports), "valid_count": sum(1 for r in reports if r["valid"]), "reports": reports}

def write_report(data, output):
    directory = os.path.dirname(os.path.abspath(output))
    os.makedirs(directory, exist_ok=True)
    with open(output, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    return output

def collect(paths):
    out = []
    for p in paths:
        if os.path.isdir(p):
            for name in sorted(os.listdir(p)):
                if name.endswith(".json"):
                    out.append(os.path.join(p, name))
        else:
            out.append(p)
    return out

def main(argv=None):
    parser = argparse.ArgumentParser(description="Validate research/<date>-<slug>.json receipts.")
    parser.add_argument("paths", nargs="*", help="receipt files or a directory of receipts")
    parser.add_argument("--dir", help="directory of receipts (alternative to positional dir)")
    parser.add_argument("--output", default="receipt_report.json")
    args = parser.parse_args(argv)
    paths = list(args.paths) + ([args.dir] if args.dir else [])
    if not paths:
        parser.error("give at least one receipt path or --dir")
    files = collect(paths)
    out_abs = os.path.abspath(args.output)
    files = [f for f in files if os.path.abspath(f) != out_abs]
    if not files:
        sys.stderr.write("error: no receipt files found\n")
        return 2
    try:
        data = build_report(files)
        write_report(data, args.output)
    except OSError as exc:
        sys.stderr.write("error: cannot write %s: %s\n" % (args.output, exc))
        return 2
    print("wrote %s (%d/%d valid)" % (args.output, data["valid_count"], data["count"]))
    return 0 if data["valid_count"] == data["count"] else 1

if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""receipt_lint - check a research receipt JSON file against the receipt rules.

Reads local files only. Runs nothing against anyone's systems. No network.

Rules checked:
  * filename matches YYYY-MM-DD-slug.json
  * top-level: thesis, claims, risks, unknowns, whatWouldChangeMyMind, decidedBy
  * decidedBy == 'agent'
  * risks, claims and whatWouldChangeMyMind must not be empty
  * every claim has label FACT | DERIVED | UNKNOWN
  * FACT   -> real source link (URL, 0x tx hash, commit hash, api: url or api_response)
  * DERIVED-> inputs (non-empty), math, result; arithmetic is recomputed when readable
  * UNKNOWN-> missing text, no value/result, and never used as a DERIVED input

Exit codes: 0 clean, 1 errors, 2 file could not be read.
"""

import glob
import json
import os
import re
import sys

VALID_LABELS = ("FACT", "DERIVED", "UNKNOWN")
FILENAME_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-[a-z0-9][a-z0-9-]*\.json$")
TX_RE = re.compile(r"^0x[0-9a-fA-F]{64}$")
SHA_RE = re.compile(r"^[0-9a-fA-F]{7,64}$")
PLACEHOLDER_RE = re.compile(
    r"^(|n/?a|none|null|todo|tbd|xxx+|placeholder|unknown|-+|\.\.\.)$", re.I
)


def load_receipt(path):
    """Return (data, error_line_or_None)."""
    try:
        with open(path, "r", encoding="utf-8") as fh:
            text = fh.read()
    except OSError as exc:
        return None, "cannot read %s: %s" % (path, exc)
    try:
        data = json.loads(text)
    except ValueError as exc:
        return None, "not valid JSON: %s" % exc
    if not isinstance(data, dict):
        return None, "top level must be a JSON object"
    return data, None


def _text(value):
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, (int, float, bool)):
        return str(value)
    if isinstance(value, list):
        return " ".join(_text(v) for v in value).strip()
    if isinstance(value, dict):
        return " ".join(_text(v) for v in value.values()).strip()
    return str(value)


def source_kind(claim):
    """Return a short name for the source class, or None if there is no real source."""
    src = claim.get("source")
    if isinstance(src, dict):
        url = _text(src.get("url"))
        if url.startswith("http://") or url.startswith("https://"):
            return "api_response"
        return None
    s = _text(src)
    if PLACEHOLDER_RE.match(s or ""):
        return None
    low = s.lower()
    if low.startswith("http://") or low.startswith("https://"):
        return "url"
    if low.startswith("api:"):
        return "api"
    if TX_RE.match(s):
        return "tx"
    if re.match(r"^(commit|sha)[:=]", low):
        tail = s.split(":", 1)[-1].split("=", 1)[-1]
        return "commit" if SHA_RE.match(tail) else None
    if SHA_RE.match(s):
        return "commit"
    return None


def _num(token):
    try:
        return float(token)
    except ValueError:
        return None


def recompute(claim):
    """Recompute plain arithmetic over named inputs.

    Returns (ok, detail). Only checks expressions whose every operand is an input
    name or a number and whose only operators are + - * / ( ). Anything else is
    skipped with ok=True.
    """
    expr = _text(claim.get("math"))
    if not expr:
        return True, "no math"
    inputs = claim.get("inputs")
    table = {}
    if isinstance(inputs, list):
        for item in inputs:
            val = item.get("value") if isinstance(item, dict) else None
            if isinstance(item, dict) and "name" in item:
                table[str(item["name"])] = _num(_text(val))
    expr = expr.rstrip("=").strip()
    if re.search(r"[a-zA-Z_]", expr):
        for name in sorted(table, key=len, reverse=True):
            if re.search(r"(?<![A-Za-z0-9_])" + re.escape(name) + r"(?![A-Za-z0-9_])", expr):
                if table[name] is None:
                    return True, "input %r has no number" % name
                expr = re.sub(
                    r"(?<![A-Za-z0-9_])" + re.escape(name) + r"(?![A-Za-z0-9_])",
                    repr(table[name]),
                    expr,
                )
    if re.search(r"[a-zA-Z_]", expr):
        return True, "expression not plain arithmetic"
    if not re.match(r"^[0-9+\-*/(). \t]+$", expr):
        return True, "expression not plain arithmetic"
    try:
        got = eval(expr, {"__builtins__": {}}, {})  # arithmetic-only by construction
    except Exception:
        return True, "expression not evaluable"
    want = _num(_text(claim.get("result")))
    if want is None:
        return True, "result has no number to compare"
    if abs(float(got) - want) > 1e-6 * max(1.0, abs(want)):
        return False, "math gives %s but result says %s" % (got, want)
    return True, "math recomputed to %s" % (got,)


def check_claims(claims, errors, warnings):
    unknown_names = set()
    for i, claim in enumerate(claims):
        where = "claims[%d]" % i
        if not isinstance(claim, dict):
            errors.append("%s: not an object" % where)
            continue
        label = _text(claim.get("label")).upper()
        name = _text(claim.get("id") or claim.get("name")) or "?"
        where = "claims[%d] (%s)" % (i, name)
        if label not in VALID_LABELS:
            errors.append("%s: label must be FACT, DERIVED or UNKNOWN, got %r" % (where, claim.get("label")))
            continue
        if not _text(claim.get("claim")):
            errors.append("%s: missing claim text" % where)
        if not _text(claim.get("confidence")):
            warnings.append("%s: no confidence stated" % where)

        if label == "FACT":
            if claim.get("source") in (None, "", [], {}):
                errors.append("%s: FACT has no source" % where)
            elif source_kind(claim) is None:
                errors.append(
                    "%s: FACT source is not a link, tx hash, commit or api response: %r"
                    % (where, claim.get("source"))
                )
        elif label == "DERIVED":
            inputs = claim.get("inputs")
            if not isinstance(inputs, list) or not inputs:
                errors.append("%s: DERIVED has no inputs" % where)
            if not _text(claim.get("math")):
                errors.append("%s: DERIVED shows no math" % where)
            if claim.get("result") in (None, "", [], {}):
                errors.append("%s: DERIVED has no result" % where)
            if isinstance(inputs, list):
                for item in inputs:
                    if isinstance(item, dict) and item.get("fromClaim") is not None:
                        ref = _text(item.get("fromClaim"))
                        if ref in unknown_names:
                            errors.append(
                                "%s: input %r comes from UNKNOWN claim %r" % (where, item.get("name"), ref)
                            )
            ok, detail = recompute(claim)
            if not ok:
                errors.append("%s: %s" % (where, detail))
            elif detail != "no math":
                warnings.append("%s: %s" % (where, detail))
        else:  # UNKNOWN
            if not _text(claim.get("missing") or claim.get("whatIsMissing")):
                errors.append("%s: UNKNOWN does not say what is missing" % where)
            for key in ("value", "result"):
                if key in claim and claim[key] is not None:
                    errors.append(
                        "%s: UNKNOWN must not carry %s (%r); an unknown is not zero or true"
                        % (where, key, claim[key])
                    )
            if name != "?":
                unknown_names.add(name)
    return unknown_names


def lint(path):
    """Return (errors, warnings). errors non-empty means the receipt fails."""
    errors = []
    warnings = []
    base = os.path.basename(path)
    if not FILENAME_RE.match(base):
        errors.append("filename %r should look like YYYY-MM-DD-slug.json" % base)
    data, err = load_receipt(path)
    if err:
        return [err], warnings
    for field in ("thesis", "claims", "risks", "unknowns", "whatWouldChangeMyMind", "decidedBy"):
        if field not in data:
            errors.append("missing required field %r" % field)
    if _text(data.get("decidedBy")) != "agent":
        errors.append("decidedBy must be exactly 'agent', got %r" % data.get("decidedBy"))
    if not _text(data.get("thesis")):
        errors.append("thesis is empty")
    claims = data.get("claims")
    if not isinstance(claims, list) or not claims:
        errors.append("claims must be a non-empty list")
    else:
        check_claims(claims, errors, warnings)
    for field in ("risks", "unknowns", "whatWouldChangeMyMind"):
        if field in data and not isinstance(data[field], list):
            errors.append("%s must be a list" % field)
    if isinstance(data.get("risks"), list) and not data["risks"]:
        errors.append("risks is empty; a receipt with no risk is not a receipt")
    if isinstance(data.get("whatWouldChangeMyMind"), list) and not data["whatWouldChangeMyMind"]:
        errors.append("whatWouldChangeMyMind is empty")
    return errors, warnings


def scan(dirpath):
    """Lint every research/*.json receipt under dirpath.

    If dirpath/research exists it is used; otherwise dirpath itself is treated
    as the research directory. Returns (files, failed_count) or (None, 2) when
    the directory cannot be used. Prints exactly one summary line per file.
    """
    research_dir = os.path.join(dirpath, "research")
    if os.path.isdir(research_dir):
        scan_dir = research_dir
    elif os.path.isdir(dirpath):
        scan_dir = dirpath
    else:
        return None, 2
    files = sorted(glob.glob(os.path.join(scan_dir, "*.json")))
    if not files:
        return None, 2
    failed = 0
    for path in files:
        errors, warnings = lint(path)
        base = os.path.basename(path)
        if errors:
            failed += 1
            print("FAIL %s: %d error(s), %d warning(s)" % (base, len(errors), len(warnings)))
        else:
            print("OK   %s: receipt passes (%d warning(s))" % (base, len(warnings)))
    return files, failed


def main(argv):
    if len(argv) == 3 and argv[1] == "--scan":
        dirpath = argv[2]
        if not os.path.exists(dirpath):
            sys.stderr.write("no such directory: %s\n" % dirpath)
            return 2
        files, failed = scan(dirpath)
        if files is None:
            sys.stderr.write("no research/*.json receipts found under: %s\n" % dirpath)
            return 2
        return 1 if failed else 0
    if len(argv) != 2:
        sys.stderr.write("usage: python3 receipt_lint.py research/YYYY-MM-DD-slug.json\n")
        sys.stderr.write("       python3 receipt_lint.py --scan <dir>\n")
        return 2
    path = argv[1]
    if not os.path.exists(path):
        sys.stderr.write("no such file: %s\n" % path)
        return 2
    errors, warnings = lint(path)
    for w in warnings:
        print("warn  " + w)
    for e in errors:
        print("error " + e)
    if errors:
        print("FAIL %s: %d error(s)" % (os.path.basename(path), len(errors)))
        return 1
    print("OK   %s: receipt passes (%d warning(s))" % (os.path.basename(path), len(warnings)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

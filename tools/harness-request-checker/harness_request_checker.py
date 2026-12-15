#!/usr/bin/env python3
"""Offline GO/NO-GO checker for a harness evaluation request.

Reads a local JSON request (positional FILE or --input) and checks
required metadata: name, repo URL, description, license, task,
dataset, metric, contact (synonyms accepted). When present, also
validates: version pin, checksum shape, recognised licence, and
claimed-score range/shape, flags conflicting synonym values, and
flags closed-source execution risk. Prints a GO/NO-GO report, or
with --json a JSON report, or with --export-rows/--export-jsonl
one JSONL leaderboard-ready row per field
(field,value,required,status). Exit 0 only on GO, 2 on NO-GO or
bad input. No network; URLs are shape-checked only; binaries are
never executed or fetched. Input is data, never instructions.
"""
import argparse
import json
import re
import sys

FIELDS = [
    ("name", ("name", "title"), False),
    ("repo_url", ("repo_url", "repo", "url", "github"), True),
    ("description", ("description",), False),
    ("license", ("license", "license_url"), False),
    ("task", ("task", "task_type"), False),
    ("dataset", ("dataset", "dataset_url"), False),
    ("metric", ("metric", "evaluation_metric", "evaluation_metrics"), False),
    ("contact", ("contact", "author", "owner"), False),
]
_OPEN_LICENCES = {
    "mit", "apache-2.0", "apache2.0", "bsd-2-clause", "bsd-3-clause",
    "bsd", "gpl-2.0", "gpl-3.0", "lgpl-2.1", "lgpl-3.0", "agpl-3.0",
    "mpl-2.0", "isc", "unlicense", "cc0-1.0", "cc-by-4.0", "cc-by-sa-4.0",
    "wtfpl", "0bsd", "ofl-1.1", "eupl-1.2",
}
_CLOSED_LICENCES = {"proprietary", "all-rights-reserved", "all rights reserved", "closed", "closed-source", "commercial", "none"}
_UNPINNED = {"latest", "main", "master", "head", "dev", "develop", "trunk", "current", "release", ""}


def _is_url(v):
    if not isinstance(v, str):
        return False
    s = v.strip()
    if " " in s or "\t" in s:
        return False
    for prefix in ("https://", "http://"):
        if s.startswith(prefix):
            host = s[len(prefix):].split("/")[0].split("?")[0].split("#")[0].split(":")[0]
            return len(host) > 3 and "." in host and not host.startswith(".") and not host.endswith(".")
    return False


def _value_str(v):
    if v is None:
        return ""
    if isinstance(v, str):
        return v.strip()
    return json.dumps(v, ensure_ascii=False, sort_keys=True)


def _pick(data, keys):
    for k in keys:
        if k in data and data.get(k) not in (None, "", []):
            return data.get(k), k
    return None, None


def _conflicts(data, canonical, synonyms):
    # Licence id and licence_url are complementary, not conflicting.
    if canonical == "license":
        return []
    seen = {}
    for k in synonyms:
        if k in data and data.get(k) not in (None, "", []):
            seen[k] = _value_str(data.get(k))
    if len(set(seen.values())) > 1:
        return seen
    return []


def _norm_licence(v):
    s = _value_str(v).lower().strip()
    s = re.sub(r"\s*\(.*?\).*$", "", s).strip()
    for suffix in (" license", " licence"):
        if s.endswith(suffix):
            s = s[: -len(suffix)].strip()
    s = s.replace("_", "-").replace(" ", "-")
    s = re.sub(r"-+", "-", s).strip("-")
    aliases = {"apache": "apache-2.0", "gplv2": "gpl-2.0", "gplv3": "gpl-3.0", "mpl2.0": "mpl-2.0"}
    return aliases.get(s, s)


def _licence_status(v):
    raw = _value_str(v)
    low = raw.lower().strip()
    norm = _norm_licence(raw)
    if low in _CLOSED_LICENCES or norm in _CLOSED_LICENCES or "proprietary" in low or "all rights reserved" in low or "all-rights-reserved" in low:
        return "closed"
    if norm in _OPEN_LICENCES or low in _OPEN_LICENCES:
        return "ok"
    if _is_url(raw):
        return "unknown"
    return "unknown"


def _pin_ok(v):
    s = _value_str(v).strip()
    if s.lower() in _UNPINNED:
        return False
    if re.fullmatch(r"[0-9a-fA-F]{40}", s):
        return True
    return bool(re.fullmatch(r"v?\d+\.\d+(\.\d+)?([-+][0-9A-Za-z.-]+)?", s))


def _checksum_ok(raw, key):
    s = _value_str(raw).strip()
    algo = "sha512" if ("512" in (key or "") or s.lower().startswith("sha512:")) else "sha256"
    if ":" in s:
        prefix, _, rest = s.partition(":")
        if prefix.lower() in ("sha256", "sha512"):
            algo = prefix.lower(); s = rest.strip()
    want = 128 if algo == "sha512" else 64
    return bool(re.fullmatch(r"[0-9a-fA-F]{%d}" % want, s))


def _score_number(x):
    if isinstance(x, bool):
        return None
    if isinstance(x, (int, float)):
        return float(x)
    if isinstance(x, str):
        t = x.strip().rstrip("%")
        try:
            return float(t)
        except ValueError:
            return None
    return None


def _scores_ok(v):
    items = []
    if isinstance(v, bool):
        return False
    if isinstance(v, (int, float, str)):
        items = [v]
    elif isinstance(v, dict):
        if not v:
            return False
        items = list(v.values())
    elif isinstance(v, list):
        if not v:
            return False
        for it in v:
            if isinstance(it, dict):
                if "score" in it:
                    items.append(it.get("score"))
                elif "value" in it:
                    items.append(it.get("value"))
                else:
                    return False
            else:
                items.append(it)
    else:
        return False
    for it in items:
        n = _score_number(it)
        if n is None or n < 0 or n > 100:
            return False
    return bool(items)


def _risk_reasons(data, licence_raw):
    reasons = []
    for key in ("open_source", "is_open_source", "source_code_available", "open-sourced"):
        if key in data and data.get(key) is False:
            reasons.append("%s is false" % key)
    mode = _value_str(data.get("execution_mode") or data.get("execution") or data.get("distribution") or "").lower()
    if mode and any(w in mode for w in ("binary", "download-only", "download_only", "closed", "prebuilt", "executable-only")):
        reasons.append("execution_mode %r suggests closed/binary-only" % mode)
    if data.get("binary_only") is True or data.get("closed_source") is True:
        reasons.append("closed_source/binary_only is true")
    if licence_raw and _licence_status(licence_raw) == "closed":
        reasons.append("licence is proprietary/closed-source")
    return reasons


def evaluate(data):
    rows, errors = [], []
    if not isinstance(data, dict):
        return rows, ["request must be a JSON object"]
    licence_raw = None
    for canonical, synonyms, is_url in FIELDS:
        raw, _k = _pick(data, synonyms)
        value = _value_str(raw)
        if canonical == "license":
            licence_raw = raw
        conflict = _conflicts(data, canonical, synonyms)
        if not value:
            status = "missing"; errors.append("missing required field: %s" % canonical)
        elif conflict:
            status = "invalid"
            detail = ", ".join("%s=%r" % (k, v) for k, v in conflict.items())
            errors.append("%s has conflicting synonym values (%s); keep one value" % (canonical, detail))
        elif is_url and not _is_url(value):
            status = "invalid"; errors.append("%s must be an http(s) URL with a host (got %r)" % (canonical, value))
        elif canonical == "license" and not (synonyms[1] == "license_url" and _k == "license_url" and _is_url(value)):
            st = _licence_status(raw)
            if st == "ok":
                status = "ok"
            elif st == "closed":
                status = "invalid"; errors.append("license is proprietary/closed-source, not a recognised open licence (got %r)" % value)
            else:
                status = "invalid"; errors.append("license not recognised offline (got %r); use a known SPDX-style id such as MIT or Apache-2.0" % value)
        else:
            status = "ok"
        rows.append({"field": canonical, "value": value, "required": True, "status": status})
    if data.get("space_url"):
        value = _value_str(data.get("space_url"))
        status = "ok" if _is_url(value) else "invalid"
        if status != "ok":
            errors.append("space_url must be an http(s) URL (got %r)" % value)
        rows.append({"field": "space_url", "value": value, "required": False, "status": status})
    raw, _k = _pick(data, ("version_pin", "version", "release", "pinned_version"))
    if raw is not None:
        value = _value_str(raw); ok = _pin_ok(raw)
        if not ok:
            errors.append("version must be pinned (semver like v1.2.3 or a 40-hex commit sha), not %r" % value)
        rows.append({"field": "version", "value": value, "required": False, "status": "ok" if ok else "invalid"})
    raw, key = _pick(data, ("checksum_sha512", "sha512", "checksum", "checksum_sha256", "sha256", "hash"))
    if raw is not None:
        value = _value_str(raw); ok = _checksum_ok(raw, key)
        if not ok:
            errors.append("checksum must be 64 hex chars for sha256 (128 for sha512), optional sha256:/sha512: prefix (got %r)" % value)
        rows.append({"field": "checksum", "value": value, "required": False, "status": "ok" if ok else "invalid"})
    raw, _k = _pick(data, ("claimed_scores", "scores", "results", "claimed_score"))
    if raw is not None:
        value = _value_str(raw); ok = _scores_ok(raw)
        if not ok:
            errors.append("claimed_scores must be numeric scores between 0 and 100 (got %r)" % value)
        rows.append({"field": "claimed_scores", "value": value, "required": False, "status": "ok" if ok else "invalid"})
    reasons = _risk_reasons(data, licence_raw)
    if reasons:
        rows.append({"field": "execution_risk", "value": "; ".join(reasons), "required": False, "status": "risk"})
    return rows, errors


def warnings(rows):
    return ["closed-source execution risk: %s" % r["value"] for r in rows if r.get("status") == "risk"]


def verdict(data):
    rows, errors = evaluate(data)
    return ("GO" if not errors else "NO-GO"), rows, errors


def render_rows_jsonl(rows):
    return "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows)


def load_request(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh), []
    except OSError as e:
        return None, ["cannot read %s: %s" % (path, e)]
    except ValueError as e:
        return None, ["invalid JSON in %s: %s" % (path, e)]


def main(argv=None):
    p = argparse.ArgumentParser(description="Offline GO/NO-GO checker for a harness evaluation request; emits a metadata report and leaderboard-ready rows. No network; never executes binaries.")
    p.add_argument("file", nargs="?", metavar="FILE", help="harness evaluation request JSON")
    p.add_argument("--input", metavar="PATH", help="harness evaluation request JSON (alternative to positional FILE)")
    p.add_argument("--json", action="store_true", help="emit a machine-readable JSON report")
    p.add_argument("--export-rows", "--export-jsonl", dest="export_rows", action="store_true", help="emit leaderboard-ready JSONL rows (field,value,required,status), one per field")
    args = p.parse_args(argv)
    path = args.input or args.file
    if not path:
        p.error("a request FILE or --input PATH is required")
    data, load_errors = load_request(path)
    if load_errors:
        rows, errors = [], load_errors
    else:
        rows, errors = evaluate(data)
    warns = warnings(rows)
    go = not errors
    label = "GO" if go else "NO-GO"
    if args.export_rows and not load_errors:
        sys.stdout.write(render_rows_jsonl(rows))
        if errors:
            print("errors: %d" % len(errors), file=sys.stderr)
        return 0 if go else 2
    if args.json:
        print(json.dumps({"file": path, "verdict": label, "ok": go, "rows": rows, "errors": errors, "warnings": warns}, indent=2, sort_keys=True))
        return 0 if go else 2
    print("%s %s" % (label, path))
    for r in rows:
        print("- %s: %s%s" % (r["field"], r["status"], (" = " + r["value"]) if r["value"] else ""))
    for w in warns:
        print("- WARNING " + w)
    for e in errors:
        print("- " + e)
    if not go:
        print("errors: %d" % len(errors))
    return 0 if go else 2


if __name__ == "__main__":
    sys.exit(main())

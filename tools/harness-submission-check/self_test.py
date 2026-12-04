#!/usr/bin/env python3
"""Self-test for harness-submission-fixtures. No args, no network.

Standalone: embeds a copy of the checker rules from
tools/harness-submission-check/check_harness.py (field list,
alias map, SPDX list, presence test) because the isolated runner
contains only this folder. Validates every record in fixtures.json:
recomputed missing/valid must equal the record's expected values.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURES = os.path.join(HERE, "fixtures.json")

# --- Copied checker rules (from tools/harness-submission-check/check_harness.py) ---
FIELDS = ("name", "repo_url", "run_command", "license")
ALIASES = {
    "name": ("name", "harness", "harness_name", "harnessName", "title", "submission_name", "submissionName"),
    "repo_url": ("repo_url", "repoUrl", "repo", "repository", "repository_url", "repositoryUrl", "github", "github_url", "url", "repoURL"),
    "run_command": ("run_command", "runCommand", "run", "run_cmd", "command", "entrypoint", "entry_point", "launch", "launch_command"),
    "license": ("license", "licence", "spdx", "spdx_id", "license_id"),
}
SPDX = ("MIT", "Apache-2.0", "GPL-2.0-only", "GPL-2.0-or-later", "GPL-3.0-only", "GPL-3.0-or-later", "LGPL-2.1-only", "LGPL-2.1-or-later", "LGPL-3.0-only", "LGPL-3.0-or-later", "AGPL-3.0-only", "AGPL-3.0-or-later", "BSD-2-Clause", "BSD-3-Clause", "ISC", "Unlicense", "CC0-1.0", "MPL-2.0", "EPL-2.0", "EUPL-1.2", "Apache 2.0", "BSD 3-Clause", "BSD 2-Clause")
SPDX_RE = re.compile(r"\b(" + "|".join(re.escape(s) for s in sorted(SPDX, key=len, reverse=True)) + r")\b", re.I)
URL_RE = re.compile(r"^https?://[^\s)\]<>\"]+$", re.I)

FAILS = []

def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)

def _clean(v):
    if v is None:
        return None
    s = str(v).strip().strip("`'\" ").rstrip(".")
    return s or None

def _from_mapping(obj):
    """Presence map field -> value using the copied alias rules."""
    found = {}
    if not isinstance(obj, dict):
        return found
    for field, names in ALIASES.items():
        if found.get(field):
            continue
        for n in names:
            if n in obj:
                val = _clean(obj[n]) if not isinstance(obj[n], (dict, list)) else None
                if val:
                    found[field] = val
                    break
    for nested_key in ("submission", "harness", "entry", "metadata"):
        if isinstance(obj.get(nested_key), dict):
            for k, v in _from_mapping(obj[nested_key]).items():
                found.setdefault(k, v)
    return found

def evaluate(submission):
    """Return (missing list in field order, valid bool, found map)."""
    found = _from_mapping(submission)
    missing = [f for f in FIELDS if f not in found]
    return missing, not missing, found

def main():
    with open(FIXTURES, encoding="utf-8") as fh:
        data = json.load(fh)
    # Dataset-level invariants
    check("dataset name", data.get("dataset") == "harness-submission-fixtures")
    check("declared fields", data.get("fields") == list(FIELDS))
    records = data.get("records")
    check("records is a list", isinstance(records, list))
    records = records if isinstance(records, list) else []
    check("record_count matches", data.get("record_count") == len(records))
    check("at least 8 records", len(records) >= 8)
    ids = [r.get("id") for r in records]
    check("ids unique", len(set(ids)) == len(ids) and all(isinstance(i, str) and i for i in ids))
    check("schema documented", isinstance(data.get("schema"), dict) and "records" in data["schema"])
    check("source documented", isinstance(data.get("source"), dict) and bool(data["source"].get("derived_from")))
    # Per-record checker-rule validation
    for rec in records:
        rid = rec.get("id", "?")
        sub = rec.get("submission")
        missing, valid, found = evaluate(sub)
        check(rid + ": expected_missing matches", missing == rec.get("expected_missing"))
        check(rid + ": expected_valid matches", valid == rec.get("expected_valid") and valid == (missing == []))
        check(rid + ": missing in field order", rec.get("expected_missing") == [f for f in FIELDS if f in (rec.get("expected_missing") or [])])
        check(rid + ": source_format known", rec.get("source_format") in ("json", "readme", "yaml", "empty"))
        check(rid + ": no empty/null field values", isinstance(sub, dict) and all(_clean(v) for v in sub.values()))
        if "repo_url" in found:
            check(rid + ": repo_url is a URL", bool(URL_RE.match(found["repo_url"])))
        if "license" in found:
            check(rid + ": license is SPDX", bool(SPDX_RE.fullmatch(found["license"])))
        if "run_command" in found:
            check(rid + ": run_command is a command", bool(re.match(r"^(python3?|uv|pip|node|npm|npx|docker|./|bash|sh)\b", found["run_command"])))
    # Domyn-Agents headless cases explicitly
    by_id = {r["id"]: r for r in records}
    ok_both = True
    for rid in ("domyn-agents-headless-json", "domyn-agents-headless-readme"):
        rec = by_id.get(rid)
        if not rec:
            ok_both = False
            continue
        s = rec["submission"]
        ok_both = ok_both and s.get("name") == "Domyn-Agents" and s.get("repo_url") == "https://github.com/example/domyn-agents" and s.get("run_command") == "python3 -m domyn_agents --headless" and "headless" in s.get("run_command", "") and s.get("license") == "MIT" and rec.get("expected_valid") is True
    check("Domyn-Agents headless JSON+README present and valid", ok_both)
    dm = by_id.get("domyn-agents-missing-license")
    check("Domyn missing-license expects [license]", bool(dm) and dm.get("expected_missing") == ["license"] and dm.get("expected_valid") is False)
    check("has valid and missing-field records", any(r.get("expected_valid") for r in records) and any(not r.get("expected_valid") for r in records))
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0

if __name__ == "__main__":
    sys.exit(main())

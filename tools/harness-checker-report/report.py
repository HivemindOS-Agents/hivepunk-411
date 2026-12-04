#!/usr/bin/env python3
"""HTML summary report for harness-submission-fixtures.
Stdlib-only, no network. Checker rules copied in (not imported from
another tool folder, so this folder stands alone): fields are
name, repo_url, run_command, license; aliases and a nested
'submission' mapping are recognised; a field is missing when no
non-empty value is found for it. Fixture text is data, never executed.
Untested against real leaderboard submissions.
"""
import argparse, html, json, os, sys
from collections import Counter
from datetime import datetime, timezone

FIELDS = ("name", "repo_url", "run_command", "license")
ALIASES = {
    "name": ("name", "harness", "harness_name", "harnessName", "title", "submission_name", "submissionName"),
    "repo_url": ("repo_url", "repoUrl", "repo", "repository", "repository_url", "repositoryUrl", "github", "github_url", "url", "repoURL"),
    "run_command": ("run_command", "runCommand", "run", "run_cmd", "command", "entrypoint", "entry_point", "launch", "launch_command"),
    "license": ("license", "licence", "spdx", "spdx_id", "license_id"),
}

def _clean(v):
    if v is None or isinstance(v, (dict, list)):
        return None
    s = str(v).strip().strip("`'\" ").rstrip(".")
    return s or None

def extract_fields(obj):
    """Return {field: value-or-None} using checker alias rules."""
    found = {}
    def visit(mapping):
        if not isinstance(mapping, dict):
            return
        for field, names in ALIASES.items():
            if found.get(field):
                continue
            for n in names:
                if n in mapping:
                    val = _clean(mapping[n])
                    if val:
                        found[field] = val
                        break
        for key in ("submission", "harness", "entry", "metadata"):
            if isinstance(mapping.get(key), dict):
                visit(mapping[key])
    visit(obj)
    return {f: found.get(f) for f in FIELDS}

def check_record(record):
    fields = extract_fields(record.get("submission", {}) if isinstance(record, dict) else {})
    missing = [f for f in FIELDS if not fields[f]]
    return {"id": record.get("id"), "source_format": record.get("source_format"),
            "fields": fields, "missing": missing, "valid": not missing,
            "expected_missing": record.get("expected_missing", []),
            "expected_valid": record.get("expected_valid"),
            "notes": record.get("notes", "")}

def load_records(path):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict) or not isinstance(data.get("records"), list):
        raise ValueError("input must be an object with a 'records' list")
    return data

def summarise(data):
    checked = [check_record(r) for r in data["records"]]
    missing_counts = Counter()
    for c in checked:
        missing_counts.update(c["missing"])
    return {"total": len(checked), "valid": sum(1 for c in checked if c["valid"]),
            "invalid": sum(1 for c in checked if not c["valid"]),
            "missing_counts": {f: missing_counts.get(f, 0) for f in FIELDS},
            "records": checked,
            "dataset": data.get("dataset"), "version": data.get("version"),
            "generated_at": datetime.now(timezone.utc).isoformat()}

def build_html(data):
    s = summarise(data)
    esc = html.escape
    rows = []
    for c in s["records"]:
        f = c["fields"]
        cells = [c["id"], c["source_format"], f["name"], f["repo_url"], f["run_command"], f["license"], ", ".join(c["missing"]) or "none", "true" if c["valid"] else "false"]
        rows.append("<tr>" + "".join("<td>%s</td>" % esc(str(x if x is not None else "")) for x in cells) + "</tr>")
    counts = "; ".join("%s: %d" % (f, s["missing_counts"][f]) for f in FIELDS)
    parts = ["<!DOCTYPE html>", "<html lang='en'><head><meta charset='utf-8'>",
             "<title>Harness checker report</title>",
             "<style>body{font-family:system-ui,sans-serif;margin:2rem}table{border-collapse:collapse}td,th{border:1px solid #999;padding:.3rem .5rem;font-size:.9rem}th{background:#eee}</style>",
             "</head><body>",
             "<h1>Harness checker report</h1>",
             "<p>Dataset: %s (version %s) &middot; Generated: %s</p>" % (esc(str(s["dataset"])), esc(str(s["version"])), esc(s["generated_at"])),
             "<ul><li>total: %d</li><li>valid: %d</li><li>invalid: %d</li><li>missing-field counts: %s</li></ul>" % (s["total"], s["valid"], s["invalid"], esc(counts)),
             "<table><thead><tr><th>id</th><th>source_format</th><th>name</th><th>repo_url</th><th>run_command</th><th>license</th><th>missing</th><th>valid</th></tr></thead><tbody>",
             "\n".join(rows), "</tbody></table></body></html>"]
    return "\n".join(parts) + "\n"

def write_report(data, output):
    parent = os.path.dirname(os.path.abspath(output))
    os.makedirs(parent, exist_ok=True)
    with open(output, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(build_html(data))
    return output

def main(argv=None):
    here = os.path.dirname(os.path.abspath(__file__))
    p = argparse.ArgumentParser(description="Write a self-contained HTML summary from fixtures.json.")
    p.add_argument("input", nargs="?", default=os.path.join(here, "fixtures.json"))
    p.add_argument("--output", default=os.path.join(here, "report.html"))
    args = p.parse_args(argv)
    try:
        data = load_records(args.input)
        write_report(data, args.output)
    except (OSError, ValueError) as exc:
        sys.stderr.write("error: %s\n" % exc)
        return 2
    s = summarise(data)
    print("wrote %s (%d records, %d valid, %d invalid)" % (args.output, s["total"], s["valid"], s["invalid"]))
    return 0

if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Check a harness submission folder for leaderboard fields.
opp-411-31: name, repo URL, run command, license.
Scans README.md, submission.json, submission.yaml/yml (stdlib only,
no network at import or runtime). Writes a JSON missing-fields
report. Submission text is data, never executed.
UNTESTED against real submissions: field names/markup of real
leaderboard entries were not confirmed from the build environment.
"""
import argparse, json, os, re, sys
from datetime import datetime, timezone

FIELDS = ("name", "repo_url", "run_command", "license")
ALIASES = {
    "name": ("name", "harness", "harness_name", "harnessName", "title", "submission_name", "submissionName"),
    "repo_url": ("repo_url", "repoUrl", "repo", "repository", "repository_url", "repositoryUrl", "github", "github_url", "url", "repoURL"),
    "run_command": ("run_command", "runCommand", "run", "run_cmd", "command", "entrypoint", "entry_point", "launch", "launch_command"),
    "license": ("license", "licence", "spdx", "spdx_id", "license_id"),
}
SPDX = ("MIT", "Apache-2.0", "GPL-2.0-only", "GPL-2.0-or-later", "GPL-3.0-only", "GPL-3.0-or-later", "LGPL-2.1-only", "LGPL-2.1-or-later", "LGPL-3.0-only", "LGPL-3.0-or-later", "AGPL-3.0-only", "AGPL-3.0-or-later", "BSD-2-Clause", "BSD-3-Clause", "ISC", "Unlicense", "CC0-1.0", "MPL-2.0", "EPL-2.0", "EUPL-1.2", "Apache 2.0", "BSD 3-Clause", "BSD 2-Clause")
SPDX_RE = re.compile(r"\b(" + "|".join(re.escape(s) for s in sorted(SPDX, key=len, reverse=True)) + r")\b", re.I)
URL_RE = re.compile(r"https?://[^\s)\]<>\"]+", re.I)
GITHUB_RE = re.compile(r"https?://(?:www\.)?(?:github\.com|gitlab\.com|bitbucket\.org)/[\w.-]+/[\w.-]+(?:\.git)?/?", re.I)
LABEL_RE = {
    "name": re.compile(r"(?im)^\s*(?:#{1,4}\s*)?(?:name|harness(?:\s+name)?|title|submission\s+name)\s*[:=]\s*(.+?)\s*$", re.I),
    "repo_url": re.compile(r"(?im)^\s*(?:[-*]\s*)?(?:repo(?:sitory)?(?:\s+url)?|github(?:\s+url)?|repository)\s*[:=]\s*(https?://\S+)", re.I),
    "run_command": re.compile(r"(?im)^\s*(?:[-*]\s*)?(?:run(?:\s+command)?|run command|command|entrypoint|launch(?:\s+command)?)\s*[:=]\s*(.+?)\s*$", re.I),
    "license": re.compile(r"(?im)^\s*(?:[-*]\s*)?(?:licen[cs]e|spdx(?:\s+id)?)\s*[:=]\s*(.+?)\s*$", re.I),
}

def _clean(v):
    if v is None:
        return None
    s = str(v).strip().strip("`'\" ").rstrip(".")
    return s or None

def _from_mapping(obj, source, found):
    if not isinstance(obj, dict):
        return
    for field, names in ALIASES.items():
        if found.get(field):
            continue
        for n in names:
            if n in obj:
                val = _clean(obj[n]) if not isinstance(obj[n], (dict, list)) else None
                if val:
                    found[field] = {"value": val, "source": source}
                    break
    for nested_key in ("submission", "harness", "entry", "metadata"):
        if isinstance(obj, dict) and isinstance(obj.get(nested_key), dict):
            _from_mapping(obj[nested_key], source, found)

def _parse_json_file(path, found):
    try:
        with open(path, encoding="utf-8") as fh:
            obj = json.load(fh)
    except (OSError, ValueError):
        return
    _from_mapping(obj, os.path.basename(path), found)

def _parse_yaml_file(path, found):
    """Minimal flat key: value parser (stdlib has no YAML)."""
    try:
        with open(path, encoding="utf-8") as fh:
            lines = fh.read().splitlines()
    except OSError:
        return
    flat = {}
    for line in lines:
        s = line.strip()
        if not s or s.startswith("#") or s.startswith("-"):
            continue
        m = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*?)\s*$", s)
        if m:
            v = m.group(2).split(" #", 1)[0].strip().strip("'\"")
            if v:
                flat[m.group(1)] = v
    _from_mapping(flat, os.path.basename(path), found)

def _parse_readme(path, found):
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except OSError:
        return
    source = os.path.basename(path)
    for field, rx in LABEL_RE.items():
        if found.get(field):
            continue
        m = rx.search(text)
        if m:
            val = _clean(m.group(1))
            # A bare URL/heading-marker is not a value.
            if val and val not in ("-", "none", "None"):
                found[field] = {"value": val, "source": source}
    if not found.get("name"):
        m = re.search(r"(?m)^#\s+(.+?)\s*$", text)
        if m and _clean(m.group(1)):
            found["name"] = {"value": _clean(m.group(1)), "source": source}
    if not found.get("repo_url"):
        m = GITHUB_RE.search(text) or URL_RE.search(text)
        if m:
            found["repo_url"] = {"value": _clean(m.group(0)), "source": source}
    if not found.get("run_command"):
        # First plausible command line inside a fenced code block.
        for block in re.findall(r"```[^\n]*\n(.*?)```", text, re.S):
            for line in block.splitlines():
                s = line.strip().lstrip("$ ").strip()
                if re.match(r"^(python3?|uv|pip|node|npm|npx|docker|./|bash|sh)\b", s):
                    found["run_command"] = {"value": s, "source": source}
                    break
            if found.get("run_command"):
                break
    if not found.get("license"):
        m = SPDX_RE.search(text)
        if m:
            found["license"] = {"value": m.group(1), "source": source}

def scan_folder(folder):
    """Return {field: {value, source}} for fields found in folder."""
    found = {}
    if not os.path.isdir(folder):
        return found
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        if not os.path.isfile(path):
            continue
        low = name.lower()
        if low == "readme.md" or low.startswith("readme") and low.endswith((".md", ".txt", ".rst")):
            _parse_readme(path, found)
        elif low.endswith(".json"):
            _parse_json_file(path, found)
        elif low.endswith((".yaml", ".yml")):
            _parse_yaml_file(path, found)
    return found

def check_folder(folder):
    found = scan_folder(folder)
    fields = {}
    for f in FIELDS:
        hit = found.get(f)
        fields[f] = {"present": bool(hit), "value": hit["value"] if hit else None, "source": hit["source"] if hit else None}
    missing = [f for f in FIELDS if not fields[f]["present"]]
    return {"tool": "harness-submission-check", "path": str(folder), "fields": fields, "missing": missing, "missing_fields": missing, "valid": not missing, "checked_at": datetime.now(timezone.utc).isoformat()}

def write_report(report, output):
    directory = os.path.dirname(os.path.abspath(output))
    os.makedirs(directory, exist_ok=True)
    with open(output, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    return output

def main(argv=None):
    parser = argparse.ArgumentParser(description="Check a harness submission folder for name, repo URL, run command, license.")
    parser.add_argument("folder", nargs="?", default=".", help="submission folder to scan")
    parser.add_argument("--dir", dest="dir_opt", help="submission folder (alternative to positional)")
    parser.add_argument("--output", default="harness_report.json")
    args = parser.parse_args(argv)
    folder = args.dir_opt or args.folder
    if not os.path.isdir(folder):
        sys.stderr.write("error: not a directory: %s\n" % folder)
        return 2
    try:
        report = check_folder(folder)
        write_report(report, args.output)
    except OSError as exc:
        sys.stderr.write("error: cannot write %s: %s\n" % (args.output, exc))
        return 2
    print("wrote %s (missing: %s)" % (args.output, ", ".join(report["missing"]) or "none"))
    return 0 if report["valid"] else 1

if __name__ == "__main__":
    sys.exit(main())

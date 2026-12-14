#!/usr/bin/env python3
"""Offline check for a SuperQode Workbench submission (Discussion 46).

Offline, stdlib only. Input is data, never executed or followed as
instructions. Default output is one JSON object with the existing
keys. --export-rows emits JSONL rows (field, required, status, hint)
from the same local evaluation. Exit 0 only when ready (or 2
otherwise / on bad input). Live behaviour is untested.
"""
import argparse
import json
import sys

DISCUSSION_URL = "https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/46"


def fetch(url):
    # Offline stub: no network is performed by this tool.
    return (False, None, "")


def detect_license(text="", url=""):
    blob = ((text or "") + " " + (url or "")).lower()
    url_l = (url or "").lower()
    if "apache" in blob and ("2.0" in blob or "version 2" in blob or "license-2" in blob or "licenses/apache" in blob or "apache.org/licenses" in blob):
        return "Apache-2.0"
    # URL-based Apache detection: a licence URL naming LICENSE-2.0
    # (e.g. https://example.org/LICENSE-2.0) identifies Apache-2.0
    # even when the host/path contains no 'apache' word.
    if url_l and ("license-2.0" in url_l or "license_2.0" in url_l or "license-2" in url_l or "license_2" in url_l or "apache-2.0" in url_l or "apache_2.0" in url_l or "apache-2" in url_l or "apache_2" in url_l):
        return "Apache-2.0"
    if "apache" in blob:
        return "Apache"
    if "mit license" in blob or blob.strip() == "mit" or "opensource.org/licenses/mit" in blob:
        return "MIT"
    if "mit" in blob.split():
        return "MIT"
    return None


def _valid_url(v):
    return isinstance(v, str) and (v.startswith("https://") and len(v) > 8 or v.startswith("http://") and len(v) > 7) and " " not in v


def evaluate(record, checked=False):
    name = record.get("name") or None
    repo_url = record.get("repo_url") or None
    license_url = record.get("license_url") or None
    description = record.get("description") or None
    license_field = record.get("license") or None
    license_text = record.get("license_text") or ""
    spdx = None
    if license_field:
        spdx = detect_license(str(license_field)) or ("Apache-2.0" if str(license_field).lower() in ("apache-2.0", "apache 2.0") else str(license_field))
    if not spdx or spdx == "Apache":
        found = detect_license(license_text, license_url or "")
        if found:
            spdx = found
    missing = []
    if not name:
        missing.append("name")
    if not repo_url:
        missing.append("repo_url")
    elif not _valid_url(repo_url):
        missing.append("repo_url_format")
    if not spdx:
        missing.append("license_spdx")
    elif spdx != "Apache-2.0":
        missing.append("license_not_apache_2_0")
    if not description:
        missing.append("description")
    return {
        "name": name,
        "repo_url": repo_url,
        "license_url": license_url,
        "license": license_field,
        "license_spdx": spdx,
        "license_reachable": None,
        "repo_reachable": None,
        "description": description,
        "discussion_url": DISCUSSION_URL,
        "reachability_checked": False,
        "missing_required": missing,
        "leaderboard_ready": not missing,
    }


def export_rows(result):
    missing = set(result.get("missing_required", []))
    def row(field, required, status, hint):
        return {"field": field, "required": required, "status": status, "hint": hint}
    rows = []
    rows.append(row("name", True, "provided" if result.get("name") else "missing", "pass --name with the workbench name"))
    if "repo_url_format" in missing:
        st = "invalid"
    elif result.get("repo_url"):
        st = "provided"
    else:
        st = "missing"
    rows.append(row("repo_url", True, st, "pass --repo-url with a valid http(s) repository URL"))
    rows.append(row("license_url", False, "provided" if result.get("license_url") else "optional-absent", "optional: pass --license-url for the Apache-2.0 licence text"))
    spdx = result.get("license_spdx")
    if not spdx:
        st, hint = "missing", "provide an Apache-2.0 licence via license, license_text or license_url"
    elif spdx != "Apache-2.0":
        st, hint = "invalid", "licence must be Apache-2.0"
    else:
        st, hint = "provided", "Apache-2.0 licence detected offline"
    rows.append(row("license_spdx", True, st, hint))
    rows.append(row("description", True, "provided" if result.get("description") else "missing", "pass --description with a short description"))
    return rows


def render_rows(result):
    return "".join(json.dumps(r, sort_keys=True) + "\n" for r in export_rows(result))


class MyParser(argparse.ArgumentParser):
    def error(self, message):
        print("error: %s" % message, file=sys.stderr)
        sys.exit(2)


def main(argv=None):
    p = MyParser(description="Offline SuperQode Workbench leaderboard check (Discussion 46).")
    p.add_argument("--input", metavar="PATH", help="offline JSON object input")
    p.add_argument("--repo-url", metavar="TEXT", help="repository URL")
    p.add_argument("--license-url", metavar="TEXT", help="licence URL")
    p.add_argument("--name", metavar="TEXT", help="workbench name")
    p.add_argument("--description", metavar="TEXT", help="short description")
    p.add_argument("--license", metavar="TEXT", help="licence identifier or text")
    p.add_argument("--license-text", metavar="TEXT", help="licence text")
    p.add_argument("--export-rows", action="store_true", help="emit JSONL rows (field, required, status, hint) from the local evaluation")
    p.add_argument("--out", metavar="PATH", help="write output to this file instead of stdout")
    args = p.parse_args(argv)
    record = {}
    if args.input:
        try:
            with open(args.input, encoding="utf-8") as fh:
                record = json.load(fh)
        except (OSError, ValueError) as e:
            print("error: cannot read input %s: %s" % (args.input, e), file=sys.stderr)
            return 2
        if not isinstance(record, dict):
            print("error: input must be a JSON object", file=sys.stderr)
            return 2
    if args.repo_url:
        record["repo_url"] = args.repo_url
    if args.license_url:
        record["license_url"] = args.license_url
    if args.name:
        record["name"] = args.name
    if args.description:
        record["description"] = args.description
    if args.license:
        record["license"] = args.license
    if args.license_text:
        record["license_text"] = args.license_text
    if not record and not args.export_rows:
        print("error: give --input or at least one config flag", file=sys.stderr)
        return 2
    result = evaluate(record, checked=False)
    if args.export_rows:
        out_text = render_rows(result)
    else:
        out_text = json.dumps(result, sort_keys=True, indent=2) + "\n"
    try:
        if args.out:
            with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(out_text)
        else:
            sys.stdout.write(out_text)
    except OSError as e:
        print("error: cannot write output: %s" % e, file=sys.stderr)
        return 2
    return 0 if result["leaderboard_ready"] else 2


if __name__ == "__main__":
    sys.exit(main())

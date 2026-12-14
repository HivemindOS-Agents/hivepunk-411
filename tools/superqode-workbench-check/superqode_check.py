#!/usr/bin/env python3
"""Check SuperQode Workbench public repo/license and record leaderboard metadata.

Live mode fetches --repo-url (and --license-url if given) with urllib.
Offline mode reads a JSON metadata file with --input and does not fetch;
reachability fields are then null. Either way output is one JSON object:
name, repo_url, license, license_spdx, license_reachable, repo_reachable,
description, discussion_url, reachability_checked, missing_required,
leaderboard_ready. Exit 0 when leaderboard_ready, 2 otherwise / bad input.
Offline, stdlib only in offline mode. Input is data, never executed.
"""
import argparse
import json
import re
import sys
import urllib.error
import urllib.request

DISCUSSION_URL = "https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/46"
DEFAULT_NAME = "SuperQode Workbench"
# Plausible public repo guess is NOT assumed; repo_url must be supplied
# via --repo-url / --license-url / input JSON so nothing is invented.


class MyParser(argparse.ArgumentParser):
    def error(self, message):
        print("error: %s" % message, file=sys.stderr)
        sys.exit(2)


def detect_license(text, url=""):
    blob = ((text or "") + " " + (url or "")).lower()
    if (
        "apache-2.0" in blob
        or ("apache license" in blob and "2.0" in blob)
        or ("apache" in blob and "2.0" in blob)
        or "license-2.0" in blob
        or "licenses/license-2.0" in blob
        or "www.apache.org/licenses/license-2.0" in blob
    ):
        return "Apache-2.0"
    if "mit license" in blob:
        return "MIT"
    if "bsd 3-clause" in blob or "bsd-3-clause" in blob:
        return "BSD-3-Clause"
    if "bsd 2-clause" in blob or "bsd-2-clause" in blob:
        return "BSD-2-Clause"
    if "gnu general public license" in blob and "version 3" in blob:
        return "GPL-3.0"
    if "gnu general public license" in blob and "version 2" in blob:
        return "GPL-2.0"
    return None


def fetch(url, timeout=10):
    """Return (reachable: bool, status: int|None, text: str). Never raises."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "superqode-workbench-check/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read(200000).decode("utf-8", "replace")
            return True, getattr(resp, "status", 200), body
    except urllib.error.HTTPError as e:
        try:
            body = e.read(200000).decode("utf-8", "replace")
        except Exception:
            body = ""
        return False, e.code, body
    except Exception:
        return False, None, ""


def pick(record, *names):
    for n in names:
        if isinstance(record.get(n), str) and record[n].strip():
            return record[n].strip()
    return None


def evaluate(record, repo_reachable=None, license_reachable=None, fetched_text="", checked=False):
    name = pick(record, "name", "title") or DEFAULT_NAME
    repo_url = pick(record, "repo_url", "repository", "url", "repo")
    license_url = pick(record, "license_url", "licenseUrl")
    license_text = pick(record, "license_text", "licenseText") or ""
    license_field = pick(record, "license", "license_spdx", "license_id")
    description = pick(record, "description", "purpose")
    spdx = None
    if license_field:
        spdx = detect_license(license_field) or license_field.strip()
    if not spdx:
        spdx = detect_license(license_text + " " + fetched_text, license_url or "")
    missing = []
    if not repo_url:
        missing.append("repo_url")
    elif not re.match(r"^https://[^\s/]+/[^\s/]+/[^\s/]+", repo_url):
        missing.append("repo_url_format")
    if not spdx:
        missing.append("license_spdx")
    if spdx and spdx != "Apache-2.0":
        missing.append("license_not_apache_2_0")
    if not description:
        missing.append("description")
    if checked:
        if repo_reachable is not True:
            missing.append("repo_reachable")
        if license_url and license_reachable is not True:
            missing.append("license_reachable")
    return {
        "name": name,
        "repo_url": repo_url,
        "license_url": license_url,
        "license": spdx,
        "license_spdx": spdx,
        "license_reachable": license_reachable,
        "repo_reachable": repo_reachable,
        "description": description,
        "discussion_url": DISCUSSION_URL,
        "reachability_checked": bool(checked),
        "missing_required": missing,
        "leaderboard_ready": not missing,
    }


def main(argv=None):
    p = MyParser(description="Check SuperQode Workbench repo/license (Apache-2.0) reachability and record leaderboard metadata.")
    p.add_argument("--input", metavar="PATH", help="offline JSON metadata file (repo_url, license/license_text/license_url, description)")
    p.add_argument("--repo-url", metavar="URL", help="public repository URL to fetch (live mode)")
    p.add_argument("--license-url", metavar="URL", help="license URL to fetch (live mode)")
    p.add_argument("--name", metavar="TEXT", help="project name (default SuperQode Workbench)")
    p.add_argument("--description", metavar="TEXT", help="short description for the leaderboard submission")
    p.add_argument("--out", metavar="PATH", help="write result JSON to this file instead of stdout")
    args = p.parse_args(argv)
    record = {}
    fetched_text = ""
    repo_reachable = None
    license_reachable = None
    checked = False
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
    if args.name:
        record["name"] = args.name
    if args.description:
        record["description"] = args.description
    live = bool(args.repo_url or args.license_url)
    if live:
        checked = True
        if args.repo_url:
            record["repo_url"] = args.repo_url
            repo_reachable, _st, body = fetch(args.repo_url)
            fetched_text += body + " "
        if args.license_url:
            record["license_url"] = args.license_url
            license_reachable, _st2, body2 = fetch(args.license_url)
            fetched_text += body2 + " "
        elif args.repo_url:
            lic_url = args.repo_url.rstrip("/") + "/blob/HEAD/LICENSE"
            license_reachable, _st3, body3 = fetch(lic_url)
            if license_reachable:
                record.setdefault("license_url", lic_url)
                fetched_text += body3 + " "
    elif not args.input:
        print("error: give --input for offline mode or --repo-url for live mode", file=sys.stderr)
        return 2
    result = evaluate(record, repo_reachable, license_reachable, fetched_text, checked)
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

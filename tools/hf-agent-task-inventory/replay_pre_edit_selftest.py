#!/usr/bin/env python3
"""Replay the pre-edit self-test of this tool against the current implementation.

Finds the newest commit that changed self_test.py in this folder (or the
commit given with --commit), takes that commit's PARENT version of
self_test.py and of fixture-like files, overlays them on a temp copy of
the current folder, runs `python3 self_test.py` there, and prints the real
output, the FAIL lines and the exit code.

It never modifies the working tree: all work happens in a temp copy.
Standard library only; needs the git command line and a checkout with
history. Everything read from git is data, never executed except the
old self_test.py, which is the thing being replayed.

Exit code: that of the replayed self-test, or 2 for a setup error
(message 'error: ...' on stderr).
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

FIXTURE_DIRS = {"fixtures", "fixture", "testdata", "tests", "data", "samples"}
FIXTURE_SUFFIXES = (".json", ".jsonl", ".csv", ".tsv")


class SetupError(Exception):
    pass


def git(args, cwd, binary=False):
    try:
        p = subprocess.run(["git"] + args, cwd=cwd, capture_output=True)
    except OSError as e:
        raise SetupError("cannot run git: %s" % e)
    if p.returncode != 0:
        raise SetupError("git %s failed: %s" % (" ".join(args), p.stderr.decode("utf-8", "replace").strip()))
    return p.stdout if binary else p.stdout.decode("utf-8", "replace")


def is_fixture(relpath):
    parts = relpath.split("/")
    name = parts[-1]
    if name == "README.md":
        return False
    if name == "self_test.py":
        return True
    if len(parts) > 1 and parts[0].lower() in FIXTURE_DIRS:
        return True
    low = name.lower()
    if low.startswith(("fixture", "sample", "expected")):
        return True
    return low.endswith(FIXTURE_SUFFIXES)


def main(argv=None):
    p = argparse.ArgumentParser(description="Run the parent-commit self_test.py and fixtures against the current implementation in a temp copy.")
    p.add_argument("--folder", metavar="DIR", help="tool folder (default: the folder holding this script)")
    p.add_argument("--commit", metavar="SHA", help="commit that edited self_test.py (default: newest one touching it)")
    p.add_argument("--overlay", action="append", default=[], metavar="PATH", help="extra path inside the folder to take from the parent commit (repeatable)")
    p.add_argument("--diff", action="store_true", help="print what the editing commit changed in the overlaid files first")
    p.add_argument("--keep", action="store_true", help="keep the temp copy and print its path")
    args = p.parse_args(argv)
    folder = os.path.abspath(args.folder or os.path.dirname(os.path.abspath(__file__)))
    try:
        if not os.path.isdir(folder):
            raise SetupError("not a directory: %s" % folder)
        root = git(["rev-parse", "--show-toplevel"], folder).strip()
        rel = os.path.relpath(folder, root).replace(os.sep, "/")
        st_path = "%s/self_test.py" % rel
        if args.commit:
            commit = git(["rev-parse", "--verify", args.commit + "^{commit}"], root).strip()
        else:
            log = git(["log", "--format=%H", "--", st_path], root).split()
            if not log:
                raise SetupError("no commit history found for %s" % st_path)
            commit = log[0]
        parent = git(["rev-parse", "--verify", commit + "^"], root).strip()
        listing = git(["ls-tree", "-r", "--name-only", parent, "--", rel], root).splitlines()
        prefix = rel + "/"
        overlay = []
        for full in listing:
            if full.startswith(prefix):
                sub = full[len(prefix):]
                if is_fixture(sub):
                    overlay.append(sub)
        for extra in args.overlay:
            extra = extra.replace(os.sep, "/").strip("/")
            if extra and extra not in overlay:
                overlay.append(extra)
        if "self_test.py" not in overlay:
            raise SetupError("self_test.py does not exist in parent commit %s" % parent[:12])
        overlay.sort()
        print("editing commit: %s" % commit)
        print("parent commit : %s" % parent)
        print("overlaid from parent: %s" % ", ".join(overlay))
        if args.diff:
            print("----- diff of overlaid files (parent -> editing commit) -----")
            d = git(["diff", parent, commit, "--"] + [prefix + o for o in overlay], root)
            print(d if d.strip() else "(no differences in overlaid files)")
        tmp = tempfile.mkdtemp(prefix="replay-selftest-")
        try:
            work = os.path.join(tmp, os.path.basename(folder) or "tool")
            shutil.copytree(folder, work, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            for sub in overlay:
                data = git(["show", "%s:%s%s" % (parent, prefix, sub)], root, binary=True)
                dest = os.path.join(work, *sub.split("/"))
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                with open(dest, "wb") as fh:
                    fh.write(data)
            print("----- running python3 self_test.py (pre-edit version) -----")
            try:
                r = subprocess.run([sys.executable, "self_test.py"], cwd=work, capture_output=True, text=True, timeout=120)
            except subprocess.TimeoutExpired:
                raise SetupError("replayed self-test timed out after 120 seconds")
            sys.stdout.write(r.stdout)
            if r.stderr:
                sys.stdout.write("[stderr]\n" + r.stderr)
            fails = [l for l in r.stdout.splitlines() if l.startswith("FAIL")]
            print("----- failing checks: %d -----" % len(fails))
            for l in fails:
                print(l)
            print("exit code: %d" % r.returncode)
            if args.keep:
                print("kept temp copy: %s" % work)
            return r.returncode
        finally:
            if not args.keep:
                shutil.rmtree(tmp, ignore_errors=True)
    except SetupError as e:
        print("error: %s" % e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

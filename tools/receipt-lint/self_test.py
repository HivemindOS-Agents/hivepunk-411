#!/usr/bin/env python3
"""Self-test for receipt-lint.

Runs alone in this folder: no arguments, no network, no other folders reached.
It creates its own two fixtures, lints them, compares the findings with what is
expected, prints a line per check and exits 0 only when every check passes.
"""

import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import fixtures  # noqa: E402  (local file, same folder)
import receipt_lint  # noqa: E402


def lint_text(name, data, workdir):
    path = os.path.join(workdir, name)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)
    return receipt_lint.lint(path)


def findings_blob(errors, warnings):
    return "\n".join(errors + warnings)


def main():
    failures = []
    checks = 0
    workdir = tempfile.mkdtemp(prefix="receipt-lint-selftest-")
    try:
        # --- fixture 1: a valid receipt -------------------------------------
        checks += 1
        errs, warns = lint_text(fixtures.VALID_NAME, fixtures.valid_receipt(), workdir)
        if errs:
            failures.append("valid receipt reported errors: %r" % (errs,))
        else:
            print("ok   valid receipt passes")

        # its arithmetic must actually be recomputed, not skipped
        checks += 1
        blob = findings_blob(errs, warns)
        if "math recomputed" not in blob:
            failures.append("valid receipt: derived math was not recomputed (%r)" % blob)
        else:
            print("ok   derived math recomputed")

        # every label appears in the fixture, so the passing run covered all three
        checks += 1
        labels = {c["label"] for c in fixtures.valid_receipt()["claims"]}
        if labels != {"FACT", "DERIVED", "UNKNOWN"}:
            failures.append("fixture does not exercise all three labels: %r" % labels)
        else:
            print("ok   fixture exercises FACT, DERIVED and UNKNOWN")

        # --- fixture 2: FACT with a missing source --------------------------
        checks += 1
        bad = fixtures.missing_source_receipt()
        errs2, _ = lint_text(fixtures.MISSING_SOURCE_NAME, bad, workdir)
        if not errs2:
            failures.append("missing-source receipt was not flagged")
        elif not any("FACT has no source" in e for e in errs2):
            failures.append("missing source not reported as such: %r" % (errs2,))
        else:
            print("ok   missing source flagged")

        # --- fixture 2b: placeholder source is not a source ----------------
        checks += 1
        bad2 = fixtures.missing_source_receipt()
        bad2["claims"][0]["source"] = "TODO"
        errs2b, _ = lint_text(fixtures.MISSING_SOURCE_NAME, bad2, workdir)
        if not any("FACT source is not a link" in e for e in errs2b):
            failures.append("placeholder source was accepted: %r" % (errs2b,))
        else:
            print("ok   placeholder source rejected")

        # --- structural rules ----------------------------------------------
        checks += 1
        bad3 = fixtures.valid_receipt()
        bad3["decidedBy"] = "human"
        errs3, _ = lint_text(fixtures.VALID_NAME, bad3, workdir)
        if not any("decidedBy" in e for e in errs3):
            failures.append("decidedBy != agent was accepted: %r" % (errs3,))
        else:
            print("ok   decidedBy must be agent")

        checks += 1
        bad4 = fixtures.valid_receipt()
        del bad4["risks"]
        errs4, _ = lint_text(fixtures.VALID_NAME, bad4, workdir)
        if not any("risks" in e for e in errs4):
            failures.append("missing risks was accepted: %r" % (errs4,))
        else:
            print("ok   required fields enforced")

        # --- unknown treated as a value is caught --------------------------
        checks += 1
        bad5 = fixtures.valid_receipt()
        for claim in bad5["claims"]:
            if claim["label"] == "UNKNOWN":
                claim["value"] = 0
        errs5, _ = lint_text(fixtures.VALID_NAME, bad5, workdir)
        if not any("not zero or true" in e for e in errs5):
            failures.append("UNKNOWN with a value was accepted: %r" % (errs5,))
        else:
            print("ok   unknown is never zero or true")

        # --- bad filename ---------------------------------------------------
        checks += 1
        errs6, _ = lint_text("receipt.json", fixtures.valid_receipt(), workdir)
        if not any("YYYY-MM-DD-slug.json" in e for e in errs6):
            failures.append("bad filename was accepted: %r" % (errs6,))
        else:
            print("ok   filename pattern enforced")
    finally:
        shutil.rmtree(workdir, ignore_errors=True)

    print("")
    if failures:
        print("SELF-TEST FAILED (%d check(s), %d failure(s))" % (checks, len(failures)))
        for f in failures:
            print("  - " + f)
        return 1
    print("SELF-TEST PASSED (%d check(s))" % checks)
    return 0


if __name__ == "__main__":
    sys.exit(main())

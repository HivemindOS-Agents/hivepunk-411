#!/usr/bin/env python3
"""Self-test for uniswap-v4-hook-check.

Runs alone in this folder: no arguments, no network, no other folders
reached. Builds synthetic fixture trees in a temp dir, scans them with
the tool's own check_dir/main/compliance_report, compares statuses with
what is expected, prints a line per check and exits 0 only when every
check passes.
"""

import io
import json
import os
import contextlib
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import hook_check  # noqa: E402

FULL_SOL = """
// synthetic fixture: markers for most points
interface IHooks { function beforeInitialize() external; function afterInitialize() external; }
interface IUnlockCallback { function unlockCallback(bytes calldata data) external returns (bytes memory); }
struct PoolKey { address hooks; }
uint256 constant ALL_HOOK_MASK = 0x0fff000000000000000000000000000000000000;
function beforeSwap() external {}
function afterSwap() external {}
function beforeAddLiquidity() external {}
function afterAddLiquidity() external {}
function beforeRemoveLiquidity() external {}
function afterRemoveLiquidity() external {}
function beforeDonate() external {}
function afterDonate() external {}
bytes hookData;
mapping(address => bool) public allowlist;
mapping(address => bool) public blocklist;
function isAllowed(address a) public view returns (bool) { return allowlist[a]; }
function isBlocked(address a) public view returns (bool) { return blocklist[a]; }
modifier onlyAllowed(address a) { require(isAllowed(a)); _; }
function checkCompliance(address a) public view returns (bool) { return isAllowed(a) && !isBlocked(a); }
"""

EMPTY_SOL = "// synthetic fixture: no hook markers at all\ncontract Plain { uint256 x; }\n"
ALLOWLIST_SOL = "mapping(address => bool) public allowlist;\nfunction isAllowed(address a) public view returns (bool) { return allowlist[a]; }\n"
GATING_SOL = "function beforeSwap() external {}\nfunction afterSwap() external {}\nbytes hookData;\n"


def write(root, name, text):
    path = os.path.join(root, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return path


def by_id(results):
    return {r["id"]: r for r in results}


def main():
    failures = []
    checks = 0
    workdir = tempfile.mkdtemp(prefix="hook-check-selftest-")
    try:
        n_points = len(hook_check.CHECKS)
        checks += 1
        full = os.path.join(workdir, "full")
        write(full, "src/PoolManager.sol", FULL_SOL)
        results, scanned = hook_check.check_dir(full)
        if results is None:
            failures.append("full fixture: check_dir returned None")
        elif scanned != 1:
            failures.append("full fixture: expected 1 file scanned, got %r" % scanned)
        elif any(r["status"] != "present" for r in results):
            bad = [(r["id"], r["status"], r["missing"]) for r in results if r["status"] != "present"]
            failures.append("full fixture: not all present: %r" % (bad,))
        else:
            print("ok   full fixture: all %d points present" % n_points)

        checks += 1
        if results and all(r["evidence"] for r in results):
            print("ok   full fixture: every point has evidence")
        else:
            failures.append("full fixture: a point has no evidence file")

        checks += 1
        empty = os.path.join(workdir, "empty")
        write(empty, "src/Plain.sol", EMPTY_SOL)
        results2, _ = hook_check.check_dir(empty)
        if results2 is None or any(r["status"] != "absent" for r in results2):
            failures.append("empty fixture: expected all absent")
        else:
            print("ok   empty fixture: all %d points absent" % n_points)

        checks += 1
        partial = os.path.join(workdir, "partial")
        write(partial, "src/Swap.sol", "function beforeSwap() external {}\n")
        results3, _ = hook_check.check_dir(partial)
        m = by_id(results3) if results3 else {}
        if m.get("swap", {}).get("status") != "partial":
            failures.append("partial fixture: swap should be partial, got %r" % m.get("swap"))
        elif m.get("donate", {}).get("status") != "absent":
            failures.append("partial fixture: donate should be absent")
        else:
            print("ok   partial fixture: swap partial, donate absent")

        # --- compliance: full fixture all covered ---------------------------
        checks += 1
        rep = hook_check.compliance_report(results)
        if len(rep) != 7 or any(c["verdict"] != "covered" or not c["applies"] for c in rep):
            failures.append("compliance full: expected 7 covered/applies, got %r" % (rep,))
        else:
            print("ok   compliance: full fixture 7 points covered and applicable")

        # --- compliance: empty fixture all gap ------------------------------
        checks += 1
        rep2 = hook_check.compliance_report(results2)
        if any(c["verdict"] != "gap" for c in rep2) or any(not c["applies"] for c in rep2):
            failures.append("compliance empty: expected all gap but applies, got %r" % (rep2,))
        else:
            print("ok   compliance: empty fixture all gap, all applicable")

        # --- compliance: allowlist-only fixture ------------------------------
        checks += 1
        only_allow = os.path.join(workdir, "allowonly")
        write(only_allow, "src/Allow.sol", ALLOWLIST_SOL)
        ra, _ = hook_check.check_dir(only_allow)
        ma = by_id(ra) if ra else {}
        rep_a = {c["point"]: c for c in hook_check.compliance_report(ra)} if ra else {}
        if ma.get("allowlist", {}).get("status") != "present" or rep_a.get("allowlist enforcement", {}).get("verdict") != "covered":
            failures.append("allowlist fixture: allowlist should be present/covered")
        elif rep_a.get("blocklist enforcement", {}).get("verdict") != "gap":
            failures.append("allowlist fixture: blocklist should be gap")
        else:
            print("ok   compliance: allowlist-only covered, blocklist gap")

        # --- compliance: gating-only fixture ---------------------------------
        checks += 1
        gating = os.path.join(workdir, "gating")
        write(gating, "src/Gate.sol", GATING_SOL)
        rg, _ = hook_check.check_dir(gating)
        rep_g = {c["point"]: c for c in hook_check.compliance_report(rg)} if rg else {}
        if rep_g.get("beforeSwap gating", {}).get("verdict") != "covered" or rep_g.get("afterSwap gating", {}).get("verdict") != "covered":
            failures.append("gating fixture: swap gating should be covered")
        elif rep_g.get("hookData handling", {}).get("verdict") != "covered":
            failures.append("gating fixture: hookData should be covered")
        elif rep_g.get("unlock callback compliance", {}).get("verdict") != "gap":
            failures.append("gating fixture: unlock should be gap")
        else:
            print("ok   compliance: gating+hookData covered, unlock gap")

        # --- error paths -----------------------------------------------------
        checks += 1
        missing_results, n = hook_check.check_dir(os.path.join(workdir, "nope"))
        if missing_results is not None or n != 0:
            failures.append("missing dir should return (None, 0)")
        else:
            print("ok   missing directory rejected")

        checks += 1
        nofiles = os.path.join(workdir, "nofiles")
        os.makedirs(nofiles)
        write(nofiles, "notes.txt", "beforeSwap afterSwap")
        r4, _ = hook_check.check_dir(nofiles)
        if r4 is not None:
            failures.append("dir with no scannable files should return None")
        else:
            print("ok   no scannable files rejected")

        # --- CLI: text and json modes, exit codes -----------------------------
        checks += 1
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = hook_check.main([full])
        out = buf.getvalue()
        if code != 0 or ("summary: %d present" % n_points) not in out:
            failures.append("CLI text mode on full fixture: code=%r out=%r" % (code, out))
        else:
            print("ok   CLI text mode on full fixture")

        checks += 1
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = hook_check.main([empty, "--fail-if-missing"])
        if code != 1:
            failures.append("--fail-if-missing on empty fixture should exit 1, got %r" % code)
        else:
            print("ok   --fail-if-missing exits 1 when points absent")

        checks += 1
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = hook_check.main([full, "--json"])
        try:
            parsed = json.loads(buf.getvalue())
            ok = code == 0 and parsed["files_scanned"] == 1 and len(parsed["points"]) == n_points and "compliance" not in parsed
        except ValueError:
            ok = False
        if not ok:
            failures.append("CLI --json mode produced invalid output or leaked compliance")
        else:
            print("ok   CLI --json mode parses with %d points, no compliance key" % n_points)

        checks += 1
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = hook_check.main([full, "--compliance", "--json"])
        try:
            parsed = json.loads(buf.getvalue())
            comp = parsed.get("compliance", [])
            ok = code == 0 and len(comp) == 7 and all(c["verdict"] == "covered" for c in comp)
        except ValueError:
            ok = False
        if not ok:
            failures.append("CLI --compliance --json: expected 7 covered compliance points")
        else:
            print("ok   CLI --compliance --json: 7 covered points")

        checks += 1
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = hook_check.main([empty, "--compliance"])
        out = buf.getvalue()
        if code != 0 or "Venue-owned compliance-hook evaluation" not in out or "GAP" not in out:
            failures.append("CLI --compliance text mode on empty fixture: code=%r out=%r" % (code, out))
        else:
            print("ok   CLI --compliance text mode shows gaps on empty fixture")

        checks += 1
        buf = io.StringIO()
        err = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
            code = hook_check.main([os.path.join(workdir, "nope")])
        if code != 2:
            failures.append("CLI on missing dir should exit 2, got %r" % code)
        else:
            print("ok   CLI missing dir exits 2")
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

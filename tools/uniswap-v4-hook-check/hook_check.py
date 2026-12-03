#!/usr/bin/env python3
"""hook_check - report Uniswap v4 hook-compatibility points in a local tree.

Reads local files only, makes no network calls, and never modifies the
tree it scans. It is a static text scan: it reports whether the markers
for each canonical v4 hook point appear in the scanned sources, with the
files that contain them as evidence. It does not compile, deploy, or
call anything.

Compliance extension: --compliance adds a venue-owned compliance-hook
evaluation. It flags which compliance points apply (beforeSwap/afterSwap
gating, allowlist/blocklist, hookData, unlock callbacks) and whether the
scanned tree covers each point (covered / partial / gap).

Exit codes: 0 scan ran (and, with --fail-if-missing, no point absent),
1 scan ran but a point is absent under --fail-if-missing, 2 bad path or
no scannable files found.
"""

import argparse
import json
import os
import re
import sys

SCANNABLE = (".sol", ".ts", ".js", ".mjs", ".py")
MAX_FILE_BYTES = 2_000_000

CHECKS = [
    {"id": "initialize", "name": "Initialize hooks (before/afterInitialize)", "patterns": [r"beforeInitialize", r"afterInitialize"]},
    {"id": "swap", "name": "Swap hooks (before/afterSwap)", "patterns": [r"beforeSwap", r"afterSwap"]},
    {"id": "add_liquidity", "name": "Add-liquidity hooks (before/afterAddLiquidity)", "patterns": [r"beforeAddLiquidity", r"afterAddLiquidity"]},
    {"id": "remove_liquidity", "name": "Remove-liquidity hooks (before/afterRemoveLiquidity)", "patterns": [r"beforeRemoveLiquidity", r"afterRemoveLiquidity"]},
    {"id": "donate", "name": "Donate hooks (before/afterDonate)", "patterns": [r"beforeDonate", r"afterDonate"]},
    {"id": "unlock_callback", "name": "Lock/unlock callback (IUnlockCallback / unlockCallback)", "patterns": [r"IUnlockCallback", r"unlockCallback"]},
    {"id": "hook_flag_mask", "name": "Hook address flag mask (ALL_HOOK_MASK / FLAG_MASK / HOOK_FLAG)", "patterns": [r"ALL_HOOK_MASK|FLAG_MASK|HOOK_FLAG"]},
    {"id": "hook_data", "name": "hookData passed through the hook call path", "patterns": [r"hookData"]},
    {"id": "poolkey_hooks", "name": "PoolKey carries a hooks address", "patterns": [r"struct\s+PoolKey", r"\bhooks\b"]},
    {"id": "swap_gating", "name": "beforeSwap gating (compliance check can revert/allow)", "patterns": [r"beforeSwap"]},
    {"id": "after_swap_gating", "name": "afterSwap gating (post-swap compliance check)", "patterns": [r"afterSwap"]},
    {"id": "allowlist", "name": "Allowlist (allowed addresses / isAllowed)", "patterns": [r"allowlist|Allowlist|ALLOWLIST|isAllowed|allowedAddress|allowedAddresses"]},
    {"id": "blocklist", "name": "Blocklist/denylist (blocked addresses / isBlocked)", "patterns": [r"blocklist|Blocklist|BLOCKLIST|denylist|Denylist|isBlocked|blockedAddress|blockedAddresses"]},
    {"id": "compliance_hook", "name": "Compliance hook marker (compliance / checkCompliance / onlyAllowed)", "patterns": [r"compliance|Compliance|checkCompliance|onlyAllowed"]},
]

# Compliance points for a venue-owned compliance hook. Each maps to a check
# id; a point always "applies" to a venue-owned hook, and the report says
# whether the scanned tree covers it.
COMPLIANCE_POINTS = [
    {"point": "beforeSwap gating", "check_id": "swap_gating", "note": "Gate or revert in beforeSwap before any swap executes."},
    {"point": "afterSwap gating", "check_id": "after_swap_gating", "note": "Post-swap check in afterSwap (e.g. recipient / limit checks)."},
    {"point": "allowlist enforcement", "check_id": "allowlist", "note": "Only allowlisted addresses may trade / hold the pool position."},
    {"point": "blocklist enforcement", "check_id": "blocklist", "note": "Blocklisted / sanctioned addresses are rejected."},
    {"point": "hookData handling", "check_id": "hook_data", "note": "hookData is read / validated in the hook call path."},
    {"point": "unlock callback compliance", "check_id": "unlock_callback", "note": "Unlock callback path is present so settlement can be gated."},
    {"point": "compliance hook wiring", "check_id": "compliance_hook", "note": "An explicit compliance check / modifier is wired into the hook."},
]


def iter_files(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        for name in sorted(filenames):
            if name.lower().endswith(SCANNABLE):
                yield os.path.join(dirpath, name)


def read_text(path):
    try:
        if os.path.getsize(path) > MAX_FILE_BYTES:
            return ""
        with open(path, "r", encoding="utf-8", errors="ignore") as fh:
            return fh.read()
    except OSError:
        return ""


def check_dir(root):
    """Scan root and return (results, files_scanned) or (None, 0)."""
    if not os.path.isdir(root):
        return None, 0
    files = list(iter_files(root))
    if not files:
        return None, 0
    texts = {}
    for path in files:
        texts[path] = read_text(path)
    results = []
    for check in CHECKS:
        found = []
        missing = []
        evidence = set()
        for pattern in check["patterns"]:
            rx = re.compile(pattern)
            hits = [p for p, t in texts.items() if rx.search(t)]
            if hits:
                found.append(pattern)
                for p in hits:
                    evidence.add(os.path.relpath(p, root))
            else:
                missing.append(pattern)
        if not missing:
            status = "present"
        elif found:
            status = "partial"
        else:
            status = "absent"
        results.append({"id": check["id"], "name": check["name"], "status": status, "found": found, "missing": missing, "evidence": sorted(evidence)})
    return results, len(files)


def compliance_report(results):
    """Flag which venue-owned compliance points apply and their coverage.

    Every listed point applies to a venue-owned compliance hook; the
    verdict reports coverage in the scanned tree: covered (present),
    partial (partial), gap (absent).
    """
    by_id = {r["id"]: r for r in results}
    report = []
    verdict_map = {"present": "covered", "partial": "partial", "absent": "gap"}
    for cp in COMPLIANCE_POINTS:
        r = by_id.get(cp["check_id"], {"status": "absent", "evidence": []})
        report.append({"point": cp["point"], "check_id": cp["check_id"], "applies": True, "status": r["status"], "verdict": verdict_map.get(r["status"], "gap"), "evidence": r.get("evidence", []), "note": cp["note"]})
    return report


def render_text(results, scanned, root, compliance=None):
    lines = ["Uniswap v4 hook-compatibility check", "root: %s" % root, "files scanned: %d" % scanned, ""]
    for r in results:
        lines.append("%-8s %s" % (r["status"].upper(), r["name"]))
        if r["evidence"]:
            lines.append("         evidence: %s" % ", ".join(r["evidence"]))
        if r["missing"]:
            lines.append("         missing: %s" % ", ".join(r["missing"]))
    counts = {s: sum(1 for r in results if r["status"] == s) for s in ("present", "partial", "absent")}
    lines.append("")
    lines.append("summary: %d present, %d partial, %d absent of %d points" % (counts["present"], counts["partial"], counts["absent"], len(results)))
    if compliance is not None:
        lines.extend(["", "Venue-owned compliance-hook evaluation", ""])
        for c in compliance:
            lines.append("%-8s applies=%s %s" % (c["verdict"].upper(), c["applies"], c["point"]))
            if c["evidence"]:
                lines.append("         evidence: %s" % ", ".join(c["evidence"]))
            lines.append("         note: %s" % c["note"])
        covered = sum(1 for c in compliance if c["verdict"] == "covered")
        gaps = sum(1 for c in compliance if c["verdict"] == "gap")
        lines.append("")
        lines.append("compliance: %d covered, %d gap of %d applicable points" % (covered, gaps, len(compliance)))
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Static check of v4 hook-compatibility points in a local tree.")
    parser.add_argument("path", help="local directory to scan (read-only)")
    parser.add_argument("--json", action="store_true", help="print JSON instead of text")
    parser.add_argument("--fail-if-missing", action="store_true", help="exit 1 if any point is absent")
    parser.add_argument("--compliance", action="store_true", help="include venue-owned compliance-hook evaluation")
    args = parser.parse_args(argv)
    results, scanned = check_dir(args.path)
    if results is None:
        sys.stderr.write("no directory or no scannable files (.sol/.ts/.js/.mjs/.py) under: %s\n" % args.path)
        return 2
    compliance = compliance_report(results) if args.compliance else None
    if args.json:
        payload = {"root": args.path, "files_scanned": scanned, "points": results}
        if compliance is not None:
            payload["compliance"] = compliance
        print(json.dumps(payload, indent=2))
    else:
        sys.stdout.write(render_text(results, scanned, args.path, compliance))
    if args.fail_if_missing and any(r["status"] == "absent" for r in results):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

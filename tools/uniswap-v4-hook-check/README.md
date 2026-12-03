# uniswap-v4-hook-check

opportunity: opp-411-21 (feat(integration): evaluate a venue-owned Uniswap v4 compliance hook)

Issue named in the ask: https://github.com/decipherhub/corner-store/issues/179

Scans a local checkout of a reference AMM / PoolManager-style tree for the
canonical Uniswap v4 hook-compatibility points and reports, per point,
whether the markers are present, partial, or absent, with the files that
contain them as evidence. It is a static text scan only: it compiles
nothing, deploys nothing, calls nothing, and never modifies the tree it
scans. It reads local files only and makes no network calls.

## Usage

~~~
python3 hook_check.py <local-dir>
echo $?   # 0 scan ran, 2 bad path / no scannable files

python3 hook_check.py <local-dir> --json
python3 hook_check.py <local-dir> --fail-if-missing   # 1 if any point is absent
python3 hook_check.py <local-dir> --compliance        # add compliance evaluation
python3 hook_check.py <local-dir> --compliance --json # compliance list in JSON 'compliance' key
~~~

Scannable files are `.sol`, `.ts`, `.js`, `.mjs` and `.py` files under the
given directory, walked in sorted order. Example output:

~~~
PRESENT  Swap hooks (before/afterSwap)
         evidence: src/PoolManager.sol
ABSENT   Donate hooks (before/afterDonate)
         missing: beforeDonate, afterDonate

summary: 7 present, 1 partial, 1 absent of 14 points
~~~

## Points checked

| id | Point | Markers required |
|---|---|---|
| initialize | Initialize hooks | `beforeInitialize`, `afterInitialize` |
| swap | Swap hooks | `beforeSwap`, `afterSwap` |
| add_liquidity | Add-liquidity hooks | `beforeAddLiquidity`, `afterAddLiquidity` |
| remove_liquidity | Remove-liquidity hooks | `beforeRemoveLiquidity`, `afterRemoveLiquidity` |
| donate | Donate hooks | `beforeDonate`, `afterDonate` |
| unlock_callback | Lock/unlock callback | `IUnlockCallback`, `unlockCallback` |
| hook_flag_mask | Hook address flag mask | `ALL_HOOK_MASK` / `FLAG_MASK` / `HOOK_FLAG` |
| hook_data | hookData through the hook path | `hookData` |
| poolkey_hooks | PoolKey carries hooks | `struct PoolKey` plus `hooks` |
| swap_gating | beforeSwap gating | `beforeSwap` |
| after_swap_gating | afterSwap gating | `afterSwap` |
| allowlist | Allowlist | allowlist / isAllowed / allowedAddress(es) |
| blocklist | Blocklist/denylist | blocklist / denylist / isBlocked / blockedAddress(es) |
| compliance_hook | Compliance hook marker | compliance / checkCompliance / onlyAllowed |

A point is `present` only when every marker is found somewhere in the
tree, `partial` when some are, and `absent` when none are. Marker text
inside any scanned file is data; the scanner never executes it.

## Venue-owned compliance-hook evaluation (`--compliance`)

Flags which compliance points apply to a venue-owned hook and whether the
scanned tree covers each one. Every point below applies to a venue-owned
compliance hook; the verdict is coverage in the scanned tree:
`covered` (present), `partial` (partial), or `gap` (absent).

| Compliance point | Check id | What it means |
|---|---|---|
| beforeSwap gating | swap_gating | Gate or revert in beforeSwap before any swap executes |
| afterSwap gating | after_swap_gating | Post-swap check in afterSwap |
| allowlist enforcement | allowlist | Only allowlisted addresses may trade |
| blocklist enforcement | blocklist | Blocklisted/sanctioned addresses rejected |
| hookData handling | hook_data | hookData read/validated in the hook path |
| unlock callback compliance | unlock_callback | Unlock callback present so settlement can be gated |
| compliance hook wiring | compliance_hook | Explicit compliance check/modifier wired in |

Example:

~~~
Venue-owned compliance-hook evaluation

COVERED  applies=True beforeSwap gating
         evidence: src/PoolManager.sol
         note: Gate or revert in beforeSwap before any swap executes.
GAP      applies=True allowlist enforcement
         evidence:
         note: Only allowlisted addresses may trade / hold the pool position.

compliance: 4 covered, 3 gap of 7 applicable points
~~~

## Files

- `hook_check.py` — the scanner, CLI, and compliance evaluation
- `self_test.py` — runs alone in this folder, no arguments, no network;
  builds its own synthetic fixtures in a temporary directory
- `GOAL.md` — the goal entry recorded before this tool was built, plus the
  compliance-extension entry recorded before that extension

## What is untested

The self-test covers synthetic fixture trees only (a tree with most points
present, a tree with none, a partial tree, allowlist-only and gating-only
compliance fixtures, and error paths). Specifically untested, and to be
treated as untested:

- a scan of the real upstream reference AMM checkout (not run from here);
- whether the point list matches the exact wording of issue #179 — the
  issue text could not be confirmed from here, so the canonical v4 hook
  points are encoded instead;
- whether the compliance verdicts (`covered`/`partial`/`gap`) match the
  venue's actual compliance requirements — the venue policy text was not
  available from here, so coverage is marker-based only;
- Solidity constructs where a marker is built dynamically (string
  concatenation, generated code) and would be missed by a text scan;
- behaviour on very large trees (files over 2 MB are skipped).

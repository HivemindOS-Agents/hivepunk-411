#!/usr/bin/env python3
'''Self-test for uniswap-v4-hook-check (compact).

Runs alone in this folder: no arguments, no network. Builds synthetic
fixture trees in a temp dir, drives the tool's own functions and main(),
prints one line per check and exits 0 only if every check passes.
'''

import contextlib
import io
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import hook_check as hc  # noqa: E402

NL = chr(10)
FULL = NL.join([
    'interface IUnlockCallback { function unlockCallback(bytes calldata d) external returns (bytes memory); }',
    'struct PoolKey { address hooks; }',
    'uint256 constant ALL_HOOK_MASK = 0x0fff;',
    'function beforeInitialize() external {}',
    'function afterInitialize() external {}',
    'function beforeSwap() external {}',
    'function afterSwap() external {}',
    'function beforeAddLiquidity() external {}',
    'function afterAddLiquidity() external {}',
    'function beforeRemoveLiquidity() external {}',
    'function afterRemoveLiquidity() external {}',
    'function beforeDonate() external {}',
    'function afterDonate() external {}',
    'bytes hookData;',
    'mapping(address => bool) public allowlist;',
    'mapping(address => bool) public blocklist;',
    'function isAllowed(address a) public view returns (bool) { return allowlist[a]; }',
    'function isBlocked(address a) public view returns (bool) { return blocklist[a]; }',
    'modifier onlyAllowed(address a) { require(isAllowed(a)); _; }',
    'function checkCompliance(address a) public view returns (bool) { return isAllowed(a) && !isBlocked(a); }',
]) + NL
EMPTY = 'contract Plain { uint256 x; }' + NL
ALLOW = NL.join(['mapping(address => bool) public allowlist;', 'function isAllowed(address a) public view returns (bool) { return allowlist[a]; }']) + NL
GATE = NL.join(['function beforeSwap() external {}', 'function afterSwap() external {}', 'bytes hookData;']) + NL

FAILS = []
COUNT = [0]


def tree(root, name, text):
    # Shared fixture helper: write text to root/name, return root.
    path = os.path.join(root, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(text)
    return root


def run(argv):
    # Run hook_check.main, return (exit code, stdout, stderr).
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = hc.main(argv)
    return code, out.getvalue(), err.getvalue()


def snapshot(root):
    snap = []
    for dp, _, fns in os.walk(root):
        for fn in sorted(fns):
            p = os.path.join(dp, fn)
            with open(p, 'rb') as fh:
                snap.append((os.path.relpath(p, root), fh.read()))
    return sorted(snap)


def verdicts(root):
    r, _ = hc.check_dir(root)
    return {c['point']: c['verdict'] for c in hc.compliance_report(r)}


def check(name, fn):
    COUNT[0] += 1
    try:
        problem = fn()
    except Exception as exc:  # a crash is a failure, not a pass
        problem = 'exception %s: %s' % (type(exc).__name__, exc)
    if problem:
        FAILS.append('%s: %s' % (name, problem))
        print('FAIL %s -> %s' % (name, problem))
    else:
        print('ok   %s' % name)


def main():
    w = tempfile.mkdtemp(prefix='hook-check-selftest-')
    full = tree(os.path.join(w, 'full'), 'src/PoolManager.sol', FULL)
    empty = tree(os.path.join(w, 'empty'), 'src/Plain.sol', EMPTY)
    n = len(hc.CHECKS)
    try:
        fr, _ = hc.check_dir(full)
        er, _ = hc.check_dir(empty)
        fc = hc.compliance_report(fr)
        ec = hc.compliance_report(er)

        check('full fixture: all points present with evidence', lambda: None if fr and all(r['status'] == 'present' and r['evidence'] for r in fr) else 'not all present with evidence')
        check('empty fixture: all points absent', lambda: None if er and all(r['status'] == 'absent' for r in er) else 'not all absent')

        def partial():
            r, _ = hc.check_dir(tree(os.path.join(w, 'partial'), 'a.sol', 'function beforeSwap() external {}' + NL))
            m = {x['id']: x['status'] for x in r}
            return None if m['swap'] == 'partial' and m['donate'] == 'absent' else m
        check('partial fixture: swap partial, donate absent', partial)

        check('compliance: full 7 covered and applicable', lambda: None if len(fc) == 7 and all(c['verdict'] == 'covered' and c['applies'] for c in fc) else 'unexpected verdicts')
        check('compliance: empty all gap', lambda: None if len(ec) == 7 and all(c['verdict'] == 'gap' for c in ec) else 'unexpected verdicts')

        def allow():
            v = verdicts(tree(os.path.join(w, 'allow'), 'a.sol', ALLOW))
            return None if v['allowlist enforcement'] == 'covered' and v['blocklist enforcement'] == 'gap' else v
        check('compliance: allowlist-only covered, blocklist gap', allow)

        def gate():
            v = verdicts(tree(os.path.join(w, 'gate'), 'a.sol', GATE))
            ok = v['beforeSwap gating'] == v['afterSwap gating'] == v['hookData handling'] == 'covered' and v['unlock callback compliance'] == 'gap'
            return None if ok else v
        check('compliance: gating and hookData covered, unlock gap', gate)

        def errors():
            if hc.check_dir(os.path.join(w, 'nope')) != (None, 0):
                return 'missing dir not rejected'
            nf = tree(os.path.join(w, 'nofiles'), 'notes.txt', 'beforeSwap')
            if hc.check_dir(nf)[0] is not None:
                return 'no-scannable dir not rejected'
            return None if run([os.path.join(w, 'nope')])[0] == 2 else 'CLI missing dir should exit 2'
        check('error paths: missing dir / no scannable files', errors)

        def cli_modes():
            c, o, _ = run([full])
            if c != 0 or ('summary: %d present' % n) not in o:
                return 'text mode code %r' % c
            if run([empty, '--fail-if-missing'])[0] != 1:
                return '--fail-if-missing should exit 1'
            c, o, _ = run([full, '--json'])
            p = json.loads(o)
            if c != 0 or len(p['points']) != n or 'compliance' in p or 'report' in p:
                return 'json mode wrong or leaked keys'
            c, o, _ = run([full, '--compliance', '--json'])
            comp = json.loads(o).get('compliance', [])
            return None if c == 0 and len(comp) == 7 else 'compliance json wrong'
        check('CLI text/json/compliance modes and --fail-if-missing', cli_modes)

        def render():
            md = hc.render_markdown(fr, 1, 'root', fc)
            need = [
                '# Uniswap v4 hook-compatibility report',
                '- Files scanned: 1',
                '%d present, 0 partial, 0 absent of %d points' % (n, n),
                '| present | Swap hooks (before/afterSwap) | src/PoolManager.sol | - |',
                '## Venue-owned compliance-hook evaluation',
                '7 covered, 0 gap of 7',
            ]
            miss = [s for s in need if s not in md]
            if miss:
                return 'missing %r' % miss
            if '## Venue-owned' in hc.render_markdown(fr, 1, 'root'):
                return 'compliance section shown without compliance'
            if '0 covered, 7 gap of 7' not in hc.render_markdown(er, 1, 'root', ec):
                return 'empty render lacks gap summary'
            want = 'a' + chr(92) + '|b c'
            return None if hc._md_cell('a|b' + NL + 'c') == want else 'cell escape wrong'
        check('Markdown render: sections, counts, rows, escaping', render)

        def report_file():
            before = snapshot(full)
            path = os.path.join(w, 'out', 'deep', 'r.md')
            text = hc.write_markdown_report(path, fr, 1, full, fc)
            if not os.path.isfile(path):
                return 'report not written'
            with open(path, encoding='utf-8') as fh:
                if fh.read() != text:
                    return 'file differs from returned text'
            return None if snapshot(full) == before else 'scanned tree changed'
        check('report file: new parent dirs created, tree unchanged', report_file)

        def report_cli():
            path = os.path.join(w, 'cli', 'sub', 'hook.md')
            c, o, _ = run([full, '--report', path])
            if c != 0 or ('report written: %s' % path) not in o:
                return 'text mode: code=%r' % c
            with open(path, encoding='utf-8') as fh:
                md = fh.read()
            if '## Venue-owned compliance-hook evaluation' not in md or '## Hook-compatibility points' not in md:
                return 'report file lacks sections (--report must imply compliance)'
            path2 = os.path.join(w, 'cli', 'sub2', 'j.md')
            c, o, _ = run([full, '--report', path2, '--json'])
            p = json.loads(o)
            if c != 0 or p.get('report') != path2 or len(p.get('compliance', [])) != 7 or not os.path.isfile(path2):
                return 'json mode: report key or file wrong'
            blocker = tree(os.path.join(w, 'blk'), 'blocker', 'x')
            c, _, e = run([full, '--report', os.path.join(blocker, 'blocker', 'r.md')])
            return None if c == 2 and 'cannot write report' in e else 'unwritable path: code=%r' % c
        check('--report CLI: text, json key, unwritable path exits 2', report_cli)

        def gap_flag():
            c, o, _ = run([empty, '--fail-if-compliance-gap'])
            if c != 1 or 'Venue-owned compliance-hook evaluation' not in o:
                return 'empty fixture: expected exit 1 with compliance output, got %r' % c
            c, o, _ = run([full, '--fail-if-compliance-gap'])
            if c != 0 or 'compliance: 7 covered, 0 gap' not in o:
                return 'full fixture: expected exit 0, got %r' % c
            c, o, _ = run([empty, '--fail-if-compliance-gap', '--json'])
            return None if c == 1 and 'compliance' in json.loads(o) else 'json: code=%r' % c
        check('--fail-if-compliance-gap: exit 1 on empty, 0 on full', gap_flag)

        def no_flag_no_gap_exit():
            return None if run([empty, '--compliance'])[0] == 0 else '--compliance alone must not fail'
        check('--compliance alone exits 0 even with gaps', no_flag_no_gap_exit)
    finally:
        shutil.rmtree(w, ignore_errors=True)

    print('')
    if FAILS:
        print('SELF-TEST FAILED (%d check(s), %d failure(s))' % (COUNT[0], len(FAILS)))
        for f in FAILS:
            print('  - ' + f)
        return 1
    print('SELF-TEST PASSED (%d check(s))' % COUNT[0])
    return 0


if __name__ == '__main__':
    sys.exit(main())

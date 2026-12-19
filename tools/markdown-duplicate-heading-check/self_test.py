import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, 'dup_heading_check.py')
FENCE = '`' * 3

CASES = [
    ('unique passes', '# A\n## B\n## C\n', 0),
    ('same-level duplicate fails', '## B\ntext\n## B\n', 1),
    ('different levels pass', '# Intro\n## Intro\n', 0),
    ('fenced duplicate ignored', '## B\n' + FENCE + '\n## B\n' + FENCE + '\n', 0),
]


def run(path):
    return subprocess.run([sys.executable, TOOL, path], capture_output=True, text=True)


def main():
    bad = 0
    with tempfile.TemporaryDirectory() as d:
        for name, body, want in CASES:
            p = os.path.join(d, 'x.md')
            with open(p, 'w') as fh:
                fh.write(body)
            r = run(p)
            ok = r.returncode == want
            if want == 1:
                ok = ok and ':3:' in r.stdout
            print(('ok   ' if ok else 'FAIL ') + name)
            bad += not ok
        sub = os.path.join(d, 'sub')
        os.mkdir(sub)
        with open(os.path.join(sub, 'y.md'), 'w') as fh:
            fh.write('# T\n# T\n')
        r = run(d)
        ok = r.returncode == 1 and 'y.md:2:' in r.stdout
        print(('ok   ' if ok else 'FAIL ') + 'directory recursion')
        bad += not ok
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())

import sys
import tempfile
from os.path import join
from types import SimpleNamespace

import html_button_text_check as tool

failures = []


def check(name, cond):
    if not cond:
        failures.append(name)
        sys.stderr.write("FAIL: %s\n" % name)


def run_cli(*args):
    return SimpleNamespace(returncode=tool.main(list(args)))


FIX = {
    "present": "<button>Go</button>",
    "empty": "<p>x</p>\n<button></button>",
    "whitespace": "<button>  \n\t&nbsp; </button>",
    "nested": "<button><span>Save</span></button>",
    "nested_empty": "<button><span> </span></button>",
    "none": "<p>no buttons</p>",
}

total, empty = tool.check(FIX["present"])
check("present ok", total == 1 and not empty)
total, empty = tool.check(FIX["empty"])
check("empty found", total == 1 and len(empty) == 1 and empty[0]["line"] == 2)
total, empty = tool.check(FIX["whitespace"])
check("whitespace found", total == 1 and len(empty) == 1)
total, empty = tool.check(FIX["nested"])
check("nested span text ok", total == 1 and not empty)
total, empty = tool.check(FIX["nested_empty"])
check("nested empty span found", len(empty) == 1)
total, empty = tool.check(FIX["none"])
check("no button ok", total == 0 and not empty)

with tempfile.TemporaryDirectory() as tmp:
    for name, code in (("present", 0), ("empty", 1), ("whitespace", 1),
                       ("nested", 0), ("none", 0)):
        p = join(tmp, name + ".html")
        with open(p, "w", encoding="utf-8") as f:
            f.write(FIX[name])
        check("CLI %s exits %d" % (name, code),
              run_cli("--input", p).returncode == code)
    outp = join(tmp, "report.txt")
    r = run_cli("--input", join(tmp, "empty.html"), "--out", outp)
    with open(outp, encoding="utf-8") as f:
        rep = f.read()
    check("report written", r.returncode == 1 and "line 2" in rep)
    check("CLI missing file exits 2",
          run_cli("--input", join(tmp, "nope.html")).returncode == 2)

if failures:
    sys.stderr.write("%d check(s) failed\n" % len(failures))
    sys.exit(1)
print("all checks passed")
sys.exit(0)

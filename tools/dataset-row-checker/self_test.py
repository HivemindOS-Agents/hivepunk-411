#!/usr/bin/env python3
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import checker as m

fails = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


def kinds(lines, req=()):
    return [x["kind"] for x in m.check_lines(lines, req)["issues"]]


check("clean", m.check_lines(['{"a":1,"b":"x"}', '{"a":2,"b":"y"}'], ["a"])["verdict"] == "CLEAN")
check("invalid json", "invalid_json" in kinds(['{bad']))
check("not object", "not_object" in kinds(['[1]']))
check("missing field", "missing_field" in kinds(['{"a":1}'], ["b"]))
check("empty value", "empty_value" in kinds(['{"a":" "}']))
check("type drift", "type_drift" in kinds(['{"a":1}', '{"a":"x"}']))
check("duplicate", "duplicate" in kinds(['{"a":1,"b":2}', '{"b":2,"a":1}']))
check("blank lines skipped", m.check_lines(['', '{"a":1}', ''])["rows"] == 1)
check("bool not number", "type_drift" in kinds(['{"a":1}', '{"a":true}']))
with tempfile.TemporaryDirectory() as t:
    p = os.path.join(t, "d.jsonl")
    with open(p, "w") as f:
        f.write('{"a":1}\n{"a":2}\n')
    check("file clean exit0", m.main([p, "--require", "a"]) == 0)
    with open(p, "w") as f:
        f.write('{"a":1}\n{"a":1}\n')
    check("file dup exit2", m.main([p, "--json"]) == 2)
check("missing file exit2", m.main(["/nonexistent/x.jsonl"]) == 2)
print("SELF-TEST FAILED (%d)" % len(fails) if fails else "SELF-TEST PASSED")
sys.exit(1 if fails else 0)

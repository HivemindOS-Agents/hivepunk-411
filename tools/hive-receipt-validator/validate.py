#!/usr/bin/env python3
"""Validate Hive token receipts against receipt_schema.json.
Stdlib-only, no network. Receipt/schema files are data, never executed.
Exit codes: 0 all valid, 1 any invalid, 2 unreadable/bad JSON/bad schema/usage.
Input may be a single receipt object or a list of receipts.
Implements the JSON Schema subset used by receipt_schema.json:
type, required, properties, additionalProperties, enum, pattern,
minLength/maxLength, format=date-time, items.
"""
import argparse
import json
import os
import re
import sys
from datetime import datetime


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _is_num(v):
    return (isinstance(v, (int, float)) and not isinstance(v, bool))


TYPE_CHECKS = {
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
    "string": lambda v: isinstance(v, str),
    "integer": _is_int,
    "number": _is_num,
    "boolean": lambda v: isinstance(v, bool),
    "null": lambda v: v is None,
}


def _check_datetime(value):
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        datetime.fromisoformat(text)
        return True
    except ValueError:
        return False


def validate(value, schema, path="$"):
    errors = []
    if not isinstance(schema, dict):
        return errors
    expected = schema.get("type")
    if expected is not None:
        check = TYPE_CHECKS.get(expected)
        if check is None:
            errors.append("%s: unsupported type %r in schema" % (path, expected))
            return errors
        if not check(value):
            errors.append("%s: expected type %s" % (path, expected))
            return errors
    if "enum" in schema and value not in schema["enum"]:
        errors.append("%s: %r not in enum %r" % (path, value, schema["enum"]))
    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            errors.append("%s: shorter than minLength %d" % (path, schema["minLength"]))
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            errors.append("%s: longer than maxLength %d" % (path, schema["maxLength"]))
        if "pattern" in schema and not re.search(schema["pattern"], value):
            errors.append("%s: %r does not match pattern %r" % (path, value, schema["pattern"]))
        if schema.get("format") == "date-time" and not _check_datetime(value):
            errors.append("%s: not a date-time" % path)
    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                errors.append("%s: missing required property %r" % (path, key))
        props = schema.get("properties", {})
        for key, subschema in props.items():
            if key in value:
                errors.extend(validate(value[key], subschema, "%s.%s" % (path, key)))
        if schema.get("additionalProperties") is False:
            for key in sorted(set(value) - set(props)):
                errors.append("%s: additional property %r not allowed" % (path, key))
    if isinstance(value, list) and isinstance(schema.get("items"), dict):
        for i, item in enumerate(value):
            errors.extend(validate(item, schema["items"], "%s[%d]" % (path, i)))
    return errors


def load_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def validate_receipts(data, schema):
    receipts = data if isinstance(data, list) else [data]
    results = []
    for i, receipt in enumerate(receipts):
        if not isinstance(receipt, dict):
            results.append((i, ["$: expected type object"]))
        else:
            results.append((i, validate(receipt, schema)))
    return results


def main(argv=None):
    here = os.path.dirname(os.path.abspath(__file__))
    parser = argparse.ArgumentParser(description="Validate Hive token receipts (exit 0 valid, 1 invalid, 2 error)")
    parser.add_argument("input", nargs="?", default=os.path.join(here, "sample_receipts.json"))
    parser.add_argument("--schema", default=os.path.join(here, "receipt_schema.json"))
    args = parser.parse_args(argv)
    try:
        schema = load_json(args.schema)
        data = load_json(args.input)
    except (OSError, ValueError) as exc:
        sys.stderr.write("error: %s\n" % exc)
        return 2
    if not isinstance(schema, dict) or not isinstance(data, (dict, list)):
        sys.stderr.write("error: schema must be an object and input an object or list\n")
        return 2
    results = validate_receipts(data, schema)
    bad = 0
    for i, errors in results:
        label = receipts_label(data, i) if isinstance(data, list) else ""
        if errors:
            bad += 1
            for err in errors:
                print("invalid%s: %s" % (label, err))
        else:
            print("valid%s: ok" % label)
    if bad:
        print("invalid: %d of %d receipt(s) failed" % (bad, len(results)))
        return 1
    print("valid: %d receipt(s) passed" % len(results))
    return 0


def receipts_label(data, i):
    item = data[i] if isinstance(data, list) and i < len(data) else None
    rid = item.get("receipt_id") if isinstance(item, dict) else None
    return (" " + rid) if rid else (" [%d]" % i)


if __name__ == "__main__":
    sys.exit(main())

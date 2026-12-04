#!/usr/bin/env python3
"""Validate hive token receipts against an embedded JSON Schema.
Stdlib-only, no network. Receipt JSON is data, never executed.
Exit codes: 0 valid, 1 invalid receipt, 2 unreadable/bad input or CLI error.
The validator implements the JSON Schema subset used by RECEIPT_SCHEMA:
type, required, properties, additionalProperties, enum, pattern,
minimum, exclusiveMinimum, minLength/maxLength, items, and $schema/title
annotations (ignored for validation).
UNTESTED against real Hive chain receipts.
"""
import argparse
import json
import os
import re
import sys

RECEIPT_SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "Hive token receipt",
    "type": "object",
    "required": [
        "receipt_id",
        "token_symbol",
        "token_name",
        "amount",
        "decimals",
        "chain",
        "tx_hash",
        "from_address",
        "to_address",
        "timestamp",
        "status",
    ],
    "properties": {
        "receipt_id": {"type": "string", "minLength": 1, "maxLength": 128},
        "token_symbol": {"type": "string", "pattern": r"^[A-Z][A-Z0-9]{1,9}$"},
        "token_name": {"type": "string", "minLength": 1, "maxLength": 128},
        "amount": {"type": "number", "exclusiveMinimum": 0},
        "decimals": {"type": "integer", "minimum": 0, "maximum": 18},
        "chain": {"type": "string", "minLength": 1, "maxLength": 64},
        "tx_hash": {"type": "string", "pattern": r"^0x[0-9a-fA-F]{64}$"},
        "from_address": {"type": "string", "minLength": 1, "maxLength": 128},
        "to_address": {"type": "string", "minLength": 1, "maxLength": 128},
        "timestamp": {"type": "integer", "exclusiveMinimum": 0},
        "status": {"type": "string", "enum": ["confirmed", "pending", "failed"]},
        "network_fee": {"type": "number", "minimum": 0},
        "fee_token": {"type": "string", "minLength": 1, "maxLength": 32},
        "memo": {"type": "string", "maxLength": 512},
        "tags": {"type": "array", "items": {"type": "string"}},
    },
    "additionalProperties": False,
}


def _type_name(value):
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    if value is None:
        return "null"
    return type(value).__name__


def _matches_type(value, expected):
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "string":
        return isinstance(value, str)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "array":
        return isinstance(value, list)
    if expected == "object":
        return isinstance(value, dict)
    if expected == "null":
        return value is None
    return False


def validate_instance(value, schema, path="$"):
    """Return a list of error strings; empty means valid."""
    errors = []
    if not isinstance(schema, dict):
        return errors
    expected = schema.get("type")
    if expected is not None and not _matches_type(value, expected):
        return ["%s: expected %s, got %s" % (path, expected, _type_name(value))]
    if "enum" in schema and value not in schema["enum"]:
        errors.append("%s: %r is not one of %r" % (path, value, schema["enum"]))
    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            errors.append("%s: shorter than minLength %s" % (path, schema["minLength"]))
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            errors.append("%s: longer than maxLength %s" % (path, schema["maxLength"]))
        pattern = schema.get("pattern")
        if pattern and not re.search(pattern, value):
            errors.append("%s: %r does not match pattern %r" % (path, value, pattern))
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errors.append("%s: %r is less than minimum %r" % (path, value, schema["minimum"]))
        if "maximum" in schema and value > schema["maximum"]:
            errors.append("%s: %r is greater than maximum %r" % (path, value, schema["maximum"]))
        if "exclusiveMinimum" in schema and value <= schema["exclusiveMinimum"]:
            errors.append("%s: %r is not greater than exclusiveMinimum %r" % (path, value, schema["exclusiveMinimum"]))
    if isinstance(value, dict):
        properties = schema.get("properties", {})
        for field in schema.get("required", []):
            if field not in value:
                errors.append("%s: missing required property %r" % (path, field))
        for key, item in value.items():
            if key in properties:
                errors.extend(validate_instance(item, properties[key], "%s.%s" % (path, key)))
            elif schema.get("additionalProperties") is False:
                errors.append("%s: additional property %r is not allowed" % (path, key))
    if isinstance(value, list) and isinstance(schema.get("items"), dict):
        for index, item in enumerate(value):
            errors.extend(validate_instance(item, schema["items"], "%s[%d]" % (path, index)))
    return errors


def validate_receipt(receipt, schema=None):
    return validate_instance(receipt, RECEIPT_SCHEMA if schema is None else schema)


def load_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def main(argv=None):
    here = os.path.dirname(os.path.abspath(__file__))
    parser = argparse.ArgumentParser(description="Validate a hive token receipt JSON file against the embedded receipt schema.")
    parser.add_argument("receipt", nargs="?", default=os.path.join(here, "sample_receipts.json"), help="receipt JSON file (object, or object with 'receipts' list)")
    args = parser.parse_args(argv)
    try:
        data = load_json(args.receipt)
    except (OSError, ValueError) as exc:
        sys.stderr.write("error: cannot read receipt JSON: %s\n" % exc)
        return 2
    if isinstance(data, dict) and isinstance(data.get("receipts"), list):
        items = data["receipts"]
    elif isinstance(data, dict):
        items = [data]
    else:
        sys.stderr.write("error: receipt JSON must be an object or an object with a 'receipts' list\n")
        return 2
    all_errors = {}
    for index, item in enumerate(items):
        label = item.get("receipt_id") if isinstance(item, dict) else None
        key = label if isinstance(label, str) and label else "index-%d" % index
        errors = validate_receipt(item)
        if errors:
            all_errors[key] = errors
    if all_errors:
        for key, errors in all_errors.items():
            for error in errors:
                print("invalid %s: %s" % (key, error))
        print("invalid: %d of %d receipt(s) failed" % (len(all_errors), len(items)))
        return 1
    print("valid: %d receipt(s) passed" % len(items))
    return 0


if __name__ == "__main__":
    sys.exit(main())

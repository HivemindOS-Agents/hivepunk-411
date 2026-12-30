"""Report CSV rows whose field count differs from the header."""
import argparse
import csv
import io
import json
import sys


def check_text(text):
    """Return dict: header_len, rows (data rows seen), bad (list of dicts)."""
    reader = csv.reader(io.StringIO(text, newline=""))
    header = None
    total = 0
    bad = []
    for row in reader:
        if header is None:
            header = row
            continue
        if not row:
            continue
        total += 1
        if len(row) != len(header):
            bad.append({
                "line": reader.line_num,
                "expected": len(header),
                "found": len(row),
                "kind": "short" if len(row) < len(header) else "long",
            })
    return {"header_len": 0 if header is None else len(header),
            "rows": total, "bad": bad, "empty": header is None}


def check_file(path):
    with open(path, "r", encoding="utf-8", newline="") as f:
        return check_text(f.read())


def main(argv=None):
    p = argparse.ArgumentParser(description="CSV row length check")
    p.add_argument("--input", required=True)
    p.add_argument("--out", default=None)
    a = p.parse_args(argv)
    try:
        res = check_file(a.input)
    except (OSError, UnicodeDecodeError) as e:
        sys.stderr.write("error: %s\n" % e)
        return 2
    out = json.dumps(res, indent=2)
    if a.out:
        try:
            with open(a.out, "w", encoding="utf-8") as f:
                f.write(out + "\n")
        except OSError as e:
            sys.stderr.write("error: %s\n" % e)
            return 2
    else:
        sys.stdout.write(out + "\n")
    return 1 if res["bad"] else 0


if __name__ == "__main__":
    sys.exit(main())

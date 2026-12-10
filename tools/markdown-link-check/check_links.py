#!/usr/bin/env python3
"""Check relative links in Markdown files under a root directory.

Offline only. Markdown files are data and are never executed.
Exit 0 = every relative link resolves, 1 = missing targets,
undefined references or unused definitions were found (report
still written), 2 = usage/input/output error (no output file).
"""
import argparse
import json
import os
import re
import sys
from urllib.parse import unquote

LINK_RE = re.compile(r"!?\[([^\]]*)\]\(([^)]*)\)")
REF_RE = re.compile(r"!?\[([^\]]*)\]\[([^\]]*)\]")
SHORTCUT_RE = re.compile(r"(?<![!\]])\[([^\]]+)\]")
DEF_RE = re.compile(r"^ {0,3}\[([^\]]+)\]:\s*(.*)$")
SCHEME_RE = re.compile(r"^[a-z][a-z0-9+.-]*:", re.IGNORECASE)
FENCE_RE = re.compile(r"^\s{0,3}(" + "`" * 3 + r"|~~~)")
ATAG_RE = re.compile(r"<a\s+[^>]*?(?:name|id)\s*=\s*[\"']?([^\"'\s>]+)", re.IGNORECASE)
HEADING_RE = re.compile(r"^ {0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
RESERVED_FRAGMENTS = {"top", "readme"}


def parse_target(inner):
    s = inner.strip()
    if s.startswith("<"):
        end = s.find(">")
        return s[1:end] if end != -1 else s[1:]
    if not s:
        return ""
    return s.split()[0]


def is_external(target):
    return (target.startswith("#") or target.startswith("//")
            or bool(SCHEME_RE.match(target)))


def normalize_id(text):
    return " ".join(text.split()).lower()


def strip_fences(lines):
    out = []
    fence = None
    for lineno, raw in enumerate(lines, 1):
        line = raw.rstrip("\n").rstrip("\r")
        m = FENCE_RE.match(line)
        if m:
            if fence is None:
                fence = m.group(1)
            elif fence == m.group(1):
                fence = None
            continue
        if fence is None:
            out.append((lineno, line))
    return out


def parse_definitions(lines):
    defs = {}
    def_lines = set()
    visible = strip_fences(lines)
    i = 0
    while i < len(visible):
        lineno, line = visible[i]
        m = DEF_RE.match(line)
        if not m:
            i += 1
            continue
        ident = normalize_id(m.group(1))
        rest = m.group(2).strip()
        def_lines.add(lineno)
        i += 1
        while i < len(visible) and visible[i][1][:1] in (" ", "\t"):
            nxt = visible[i][1].strip()
            if nxt:
                def_lines.add(visible[i][0])
                rest = (rest + " " + nxt).strip()
                i += 1
            else:
                break
        if ident and ident not in defs:
            defs[ident] = {"line": lineno, "target": parse_target(rest)}
    return defs, def_lines


def slugify(text):
    s = re.sub(r"`([^`]*)`", r"\1", text)
    s = re.sub(r"<[^>]*>", "", s)
    s = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"!?\[([^\]]*)\]\[[^\]]*\]", r"\1", s)
    s = s.strip().lower()
    s = re.sub(r"[^\w\s-]", "", s, flags=re.UNICODE)
    s = s.replace(" ", "-")
    return s


def file_slugs(path):
    try:
        with open(path, encoding="utf-8") as fh:
            lines = fh.readlines()
    except (OSError, UnicodeDecodeError):
        return None
    slugs = set()
    counts = {}
    for _, line in strip_fences(lines):
        m = HEADING_RE.match(line)
        if m:
            base = slugify(m.group(2))
            if base:
                n = counts.get(base, 0)
                counts[base] = n + 1
                slugs.add(base if n == 0 else "%s-%d" % (base, n))
        for a in ATAG_RE.findall(line):
            slugs.add(a.lower())
    return slugs


def find_markdown(root):
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d != ".git")
        for name in sorted(filenames):
            if name.lower().endswith(".md"):
                found.append(os.path.join(dirpath, name))
    found.sort(key=lambda p: os.path.relpath(p, root).replace(os.sep, "/"))
    return found


def collect_rows(root, check_anchors=False, check_unused_definitions=False):
    rows = []
    for path in find_markdown(root):
        source = os.path.relpath(path, root).replace(os.sep, "/")
        try:
            with open(path, encoding="utf-8") as fh:
                lines = fh.readlines()
        except (OSError, UnicodeDecodeError) as e:
            raise ValueError("cannot read %s: %s" % (source, e))
        base = os.path.dirname(path)
        defs, def_lines = parse_definitions(lines)
        used_ids = set()
        visible = strip_fences(lines)
        for lineno, line in visible:
            if lineno in def_lines:
                continue
            hits = []
            for m in LINK_RE.finditer(line):
                hits.append((m.start(), m.end(), "inline", m.group(2), None))
            for m in REF_RE.finditer(line):
                ident = m.group(2) or m.group(1)
                hits.append((m.start(), m.end(), "ref", ident, normalize_id(ident)))
            inline_spans = [(s, e) for s, e, kind, _, _ in hits if kind == "inline"]
            for m in SHORTCUT_RE.finditer(line):
                if any(s <= m.start() < e for s, e in inline_spans):
                    continue
                if any(s <= m.start() < e for s, e, kind, _, _ in hits if kind == "ref"):
                    continue
                hits.append((m.start(), m.end(), "ref", m.group(1), normalize_id(m.group(1))))
            for s, e, kind, raw, ref_id in sorted(hits):
                target = parse_target(raw)
                row = {
                    "source": source,
                    "line": lineno,
                    "target": target,
                    "resolved": os.path.relpath(base, root).replace(os.sep, "/"),
                    "status": "ok",
                }
                if kind == "ref":
                    used_ids.add(ref_id)
                    row["reference"] = ref_id
                    if ref_id not in defs:
                        row["status"] = "undefined-reference"
                        row["target"] = ref_id
                        src_dir = os.path.dirname(source)
                        row["resolved"] = os.path.normpath(os.path.join(src_dir, ref_id)).replace(os.sep, "/") if src_dir else ref_id
                        rows.append(row)
                        continue
                    target = defs[ref_id]["target"]
                    row["target"] = target
                if target and is_external(target):
                    if target.startswith("#"):
                        row["resolved"] = source
                        row["status"] = "ok"
                        rows.append(row)
                    continue
                bare, _, fragment = target.partition("#")
                decoded = unquote(bare)
                if decoded:
                    resolved_abs = os.path.normpath(os.path.join(base, decoded))
                else:
                    resolved_abs = os.path.normpath(base)
                row["resolved"] = os.path.relpath(resolved_abs, root).replace(os.sep, "/")
                exists = bool(decoded) and os.path.exists(resolved_abs)
                row["status"] = "ok" if exists else "missing"
                if exists and check_anchors and fragment and resolved_abs.lower().endswith(".md"):
                    frag = unquote(fragment).lower()
                    slugs = file_slugs(resolved_abs)
                    if (slugs is not None and frag not in slugs and frag not in RESERVED_FRAGMENTS):
                        row["status"] = "missing-anchor"
                rows.append(row)
        if check_unused_definitions:
            for ident in sorted(defs):
                if ident in used_ids:
                    continue
                d = defs[ident]
                rows.append({
                    "source": source,
                    "line": d["line"],
                    "target": "#" + ident,
                    "resolved": source,
                    "status": "unused-definition",
                    "reference": ident,
                })
    if rows and all(r["status"] == "ok" for r in rows) and not any("reference" in r for r in rows):
        return []
    return rows


def main(argv=None):
    p = argparse.ArgumentParser(description="Check relative links in Markdown files under a root directory and report missing targets as deterministic JSONL.")
    p.add_argument("--root", required=True, help="root directory to scan recursively for .md files")
    p.add_argument("--out", default=None, help="write JSONL report here (default: stdout)")
    p.add_argument("--check-anchors", action="store_true", help="also verify #fragment targets against GitHub-style heading slugs in the target .md file")
    p.add_argument("--check-unused-definitions", action="store_true", help="also report reference definitions that no link uses")
    args = p.parse_args(argv)
    if not os.path.isdir(args.root):
        print("error: --root is not a directory: %s" % args.root, file=sys.stderr)
        return 2
    root = os.path.abspath(args.root)
    try:
        rows = collect_rows(root, args.check_anchors, args.check_unused_definitions)
    except ValueError as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    text = "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows)
    try:
        if args.out:
            with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        else:
            sys.stdout.write(text)
    except OSError as e:
        print("error: cannot write output: %s" % e, file=sys.stderr)
        return 2
    if any(r["status"] != "ok" for r in rows):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

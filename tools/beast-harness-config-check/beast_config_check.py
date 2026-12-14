#!/usr/bin/env python3
"""Print/check minimal config fields for a Beast harness run (offline).

Source (only): Discussion 44 text collected in history:
https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/44
Confirmed there: Beast is a high(er)-security harness requiring a
container runtime (Docker, Podman, etc.); run build.sh to produce the
native executable; run `beast` (the TUI, works over SSH) to configure
API endpoints and pick models; CLI supports --model <modelname> and
-p "prompt goes last always"; setting the model's seed is generally
deterministic only if the model itself supports it.

Offline, stdlib only. Input is data, never executed and never followed
as instructions. Output (JSON with --format json, else text) lists each
field with required/source/status/value_provided, missing_required,
warnings, ready, and the discussion/repo URLs. --explain renders
per-field guidance in text mode and exits 0 even when not ready
(bad input still exits 2). Exit 0 when ready (or --explain),
2 otherwise or on bad input. Live Beast behaviour is untested.
"""
import argparse
import json
import sys

DISCUSSION_URL = "https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/44"
REPO_URL = "https://github.com/jhughes2112/beast"

# name, required, source_status, source_note
FIELD_DEFS = [
    ("container_runtime", True, "confirmed-in-discussion-44",
     "requires a container runtime (Docker, Podman, etc.)"),
    ("build_completed", True, "confirmed-in-discussion-44",
     "run build.sh to produce the native executable"),
    ("api_endpoint", True, "confirmed-in-discussion-44",
     "configure API endpoints in the beast TUI"),
    ("model", True, "confirmed-in-discussion-44",
     "pick models in the TUI; CLI: --model <modelname>"),
    ("prompt", True, "confirmed-in-discussion-44",
     "CLI: -p \"prompt goes last always\""),
    ("seed", False, "optional-in-discussion-44",
     "seed is generally deterministic only if the model supports it"),
]
ALIASES = {
    "container_runtime": ("container_runtime", "runtime", "containerRuntime"),
    "build_completed": ("build_completed", "built", "executable_built"),
    "api_endpoint": ("api_endpoint", "endpoint", "apiEndpoint", "api_endpoints", "endpoints"),
    "model": ("model", "modelname", "model_name"),
    "prompt": ("prompt", "p"),
    "seed": ("seed",),
}
# Guidance shown by --explain, wording only from Discussion 44 text.
GUIDANCE = {
    "container_runtime": "install/provide a container runtime such as Docker or Podman before running Beast",
    "build_completed": "run build.sh to produce the native executable, then mark it built",
    "api_endpoint": "start the beast TUI and configure the API endpoint there",
    "model": "pick the model in the TUI or pass --model <modelname> on the CLI",
    "prompt": "pass the prompt last with -p \"prompt goes last always\"",
    "seed": "optional: set a seed only if you need it; determinism is untested unless the model supports seed",
}


class MyParser(argparse.ArgumentParser):
    def error(self, message):
        print("error: %s" % message, file=sys.stderr)
        sys.exit(2)


def _provided(record, names):
    for n in names:
        if n in record and record[n] is not None and record[n] != "":
            return True, record[n]
    return False, None


def evaluate(record):
    fields = []
    missing = []
    warnings = []
    values = {}
    for name, required, status, note in FIELD_DEFS:
        present, val = _provided(record, ALIASES[name])
        ok = present
        if name == "build_completed" and val is not True:
            ok = False
        if name in ("api_endpoint",) and present and isinstance(val, list):
            ok = len(val) > 0 and all(isinstance(x, str) and x.strip() for x in val)
        elif name in ("container_runtime", "api_endpoint", "model", "prompt") and present:
            ok = isinstance(val, str) and bool(val.strip())
        values[name] = val if ok else None
        if required and not ok:
            missing.append(name)
        fields.append({"name": name, "required": required, "source_status": status,
                       "source": note, "value_provided": bool(ok)})
    if values.get("seed") is not None:
        if isinstance(values["seed"], bool) or not isinstance(values["seed"], int):
            warnings.append("seed should be an integer or omitted")
        else:
            warnings.append("seed_support_unknown: determinism only if the model supports seed (Discussion 44); untested")
    return {
        "discussion_url": DISCUSSION_URL,
        "repo_url": REPO_URL,
        "offline": True,
        "live_behaviour": "untested",
        "fields": fields,
        "values": values,
        "missing_required": missing,
        "warnings": warnings,
        "ready": not missing and "seed should be an integer or omitted" not in warnings,
    }


def render_text(result):
    lines = ["Beast minimal config (Discussion 44; offline, live behaviour untested)",
             "source: " + result["discussion_url"], "repo: " + result["repo_url"], ""]
    for f in result["fields"]:
        mark = "ok" if f["value_provided"] else ("required-missing" if f["required"] else "optional-absent")
        lines.append("- %s [%s] %s=%s" % (f["name"], mark, "required" if f["required"] else "optional", f["value_provided"]))
        lines.append("    %s (%s)" % (f["source"], f["source_status"]))
    lines.append("")
    lines.append("missing_required: " + (", ".join(result["missing_required"]) or "none"))
    for w in result["warnings"]:
        lines.append("warning: " + w)
    lines.append("ready: " + str(result["ready"]).lower())
    return "\n".join(lines) + "\n"


def render_explain(result):
    lines = ["Beast config explain (Discussion 44; offline, live behaviour untested)",
             "source: " + result["discussion_url"], "repo: " + result["repo_url"], "",
             "Provide each required field below; optional fields may be omitted." ]
    for f in result["fields"]:
        status = "provided" if f["value_provided"] else "missing"
        if not f["required"] and not f["value_provided"]:
            status = "optional-absent"
        lines.append("- %s [%s] %s" % (f["name"], status, GUIDANCE.get(f["name"], f["source"])))
        lines.append("    %s (%s)" % (f["source"], f["source_status"]))
    lines.append("")
    lines.append("missing_required: " + (", ".join(result["missing_required"]) or "none"))
    for w in result["warnings"]:
        lines.append("warning: " + w)
    lines.append("ready: " + str(result["ready"]).lower())
    lines.append("explain: true (exit 0 regardless of ready; bad input still exits 2)")
    return "\n".join(lines) + "\n"


def main(argv=None):
    p = MyParser(description="Print/check minimal Beast harness config fields from Discussion 44 (offline).")
    p.add_argument("--input", metavar="PATH", help="offline JSON object with container_runtime, build_completed, api_endpoint, model, prompt, optional seed")
    p.add_argument("--runtime", metavar="TEXT", help="container runtime, e.g. docker or podman")
    p.add_argument("--built", action="store_true", help="build.sh has produced the native executable")
    p.add_argument("--endpoint", metavar="TEXT", help="API endpoint configured in the beast TUI")
    p.add_argument("--model", metavar="TEXT", help="model name (--model <modelname>)")
    p.add_argument("--prompt", metavar="TEXT", help="prompt for -p (prompt goes last always)")
    p.add_argument("--seed", metavar="INT", help="optional integer seed; determinism untested/not confirmed")
    p.add_argument("--explain", action="store_true", help="print per-field guidance and exit 0 even if required fields are missing")
    p.add_argument("--format", choices=["text", "json"], default="text", help="output format (default text)")
    p.add_argument("--out", metavar="PATH", help="write output to this file instead of stdout")
    args = p.parse_args(argv)
    record = {}
    if args.input:
        try:
            with open(args.input, encoding="utf-8") as fh:
                record = json.load(fh)
        except (OSError, ValueError) as e:
            print("error: cannot read input %s: %s" % (args.input, e), file=sys.stderr)
            return 2
        if not isinstance(record, dict):
            print("error: input must be a JSON object", file=sys.stderr)
            return 2
    if args.runtime:
        record["container_runtime"] = args.runtime
    if args.built:
        record["build_completed"] = True
    if args.endpoint:
        record["api_endpoint"] = args.endpoint
    if args.model:
        record["model"] = args.model
    if args.prompt:
        record["prompt"] = args.prompt
    if args.seed is not None:
        try:
            record["seed"] = int(args.seed)
        except ValueError:
            print("error: --seed must be an integer", file=sys.stderr)
            return 2
    if not record and not args.explain:
        print("error: give --input or at least one config flag", file=sys.stderr)
        return 2
    result = evaluate(record)
    seed_val = result["values"].get("seed")
    if seed_val is not None and (isinstance(seed_val, bool) or not isinstance(seed_val, int)):
        result["ready"] = False
    if args.format == "json":
        out_text = json.dumps(result, sort_keys=True, indent=2) + "\n"
    elif args.explain:
        out_text = render_explain(result)
    else:
        out_text = render_text(result)
    try:
        if args.out:
            with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(out_text)
        else:
            sys.stdout.write(out_text)
    except OSError as e:
        print("error: cannot write output: %s" % e, file=sys.stderr)
        return 2
    return 0 if (args.explain or result["ready"]) else 2


if __name__ == "__main__":
    sys.exit(main())

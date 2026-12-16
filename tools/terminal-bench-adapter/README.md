# terminal-bench-adapter

opportunity: opp-411-78 (ask: https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/52)

Stdlib-only adapter that wraps a CLI agent command for Terminal-Bench/Harbor. It fills a command template, then shows it (--dry-run), simulates it (--mock), or runs it without a shell. Nothing is fetched or installed.

## Confirmed default command

FACT (whole command): terminal-bench-2-1 README shows:

~~~bash
python3 terminal_bench_adapter.py --dry-run --agent blufox --model provider/model
~~~

which builds:

~~~bash
harbor run -d terminal-bench/terminal-bench-2-1 -a blufox -m provider/model
~~~

Optional flags appended only when given:

~~~bash
python3 terminal_bench_adapter.py --mock --agent blufox --model provider/model --task sample-task --ak reasoning_effort=high -k 5 -n 4 -e my-sandbox
~~~

## Flag labels

| Flag | Meaning | Label | Source |
|---|---|---|---|
| harbor run | run a dataset with an agent | FACT | terminal-bench-2-1 README; Harbor docs |
| -d / --dataset | dataset, here terminal-bench/terminal-bench-2-1 | FACT | Harbor docs; README |
| -a / --agent | agent identifier | FACT | Harbor docs; README |
| -m / --model | model as provider/model | FACT | Harbor docs; README |
| --ak | agent key=value passthrough, e.g. reasoning_effort=<effort> | README-only | README example |
| -k | example uses -k 5; exact meaning UNKNOWN (may be tasks or attempts) | UNKNOWN | README example only |
| -n | concurrency setting | README-only | README example |
| -e | sandbox/environment selector | README-only | README example |
| --public | public leaderboard/submission mode, meaning UNKNOWN | UNKNOWN | README snippet only; not emitted by this adapter |

Both sources were read only via a search summary in this step; exact flag semantics are not independently verified here.

## Legacy template

DEFAULT_TEMPLATE (harbor run --agent {agent} --model {model} --dataset {dataset} --task {task} --work-dir {work_dir} --max-trial-cost-usd {cost}) is kept as a module constant for self_test.py and for explicit --agent-cmd use. Its flag names are unconfirmed.

## Use

~~~bash
python3 terminal_bench_adapter.py --help
~~~

~~~bash
python3 terminal_bench_adapter.py --dry-run --json --agent blufox --model provider/model --task sample-task
~~~

Mock run on one sample task (nothing executed; unrun in this step):

~~~bash
python3 terminal_bench_adapter.py --mock --agent blufox --model provider/model --task sample-task
~~~

## Exit codes

- 0: dry-run/mock ok, or the command exited 0
- 1: executable not found, timed out, or exited non-zero
- 2: validation error

## Test

~~~bash
python3 self_test.py
~~~

Run alone in this folder. Not run by this step; the host record belongs in SELFTEST_OUTPUT.md. No pass claimed here.

## Untested / not confirmed

- Untested: live Harbor CLI, dataset availability, reward parsing.
- Untested: exact semantics of -k, -n, -e, --public beyond the README example.
- The --mock run on a sample task was not executed in this step (unrun).

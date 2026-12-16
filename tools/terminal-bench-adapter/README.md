# terminal-bench-adapter

opportunity: opp-411-78 (ask: https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/52)

Stdlib-only adapter that wraps a CLI agent command for
Terminal-Bench/Harbor. It fills a configurable command template
with agent, model, dataset, task, work-dir and cost values, then
shows it (--dry-run), simulates it (--mock), or runs it without
a shell. Nothing is fetched or installed.

## Use

~~~bash
python3 terminal_bench_adapter.py --help
~~~

Dry run (prints the command, executes nothing):

~~~bash
python3 terminal_bench_adapter.py --dry-run --agent blufox --model example-model --dataset terminal-bench@2.0 --task sample-task --work-dir . --cost 1.50
~~~

JSON report:

~~~bash
python3 terminal_bench_adapter.py --dry-run --json --agent blufox --task sample-task --cost 1.50
~~~

Mock run on one sample task (nothing executed):

~~~bash
python3 terminal_bench_adapter.py --mock --agent blufox --task sample-task --task-path ./sample-task
~~~

Real run with a custom agent command (placeholders: {agent} {model} {dataset} {task} {work_dir} {cost} {python}):

~~~bash
python3 terminal_bench_adapter.py --agent-cmd "harbor run --agent {agent} --model {model} --dataset {dataset} --task {task} --work-dir {work_dir} --max-trial-cost-usd {cost}" --agent blufox --task sample-task
~~~

## Exit codes

- 0: dry-run/mock ok, or the agent command exited 0
- 1: agent executable not found, timed out, or exited non-zero
- 2: validation error (empty agent, bad/negative cost, unresolved
  placeholder, missing --task-path, bad --timeout)

## Test

~~~bash
python3 self_test.py
~~~

Runs alone in this folder; builds a temp sample task and checks
dry-run, mock, JSON, real execution via `{python} -c ...`, and
validation failures.

## Untested / not confirmed

- Untested: live Harbor/Terminal-Bench CLI flag names and version;
  the default template must be checked against the installed CLI.
- Untested: reward/score parsing and dataset availability.
- Not run here by this step; see SELFTEST_OUTPUT.md (host-written).

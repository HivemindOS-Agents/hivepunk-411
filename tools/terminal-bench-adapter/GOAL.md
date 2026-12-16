# Goal - terminal-bench-adapter (opp-411-78)

## Checkable goal
Stdlib-only adapter wrapping a CLI agent command for Terminal-Bench/Harbor
(ask: https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/52).
Configurable: agent, model, dataset, task, work-dir, cost. A template
(--agent-cmd, default below) is filled with {agent} {model} {dataset}
{task} {work_dir} {cost} {python}; unresolved placeholders, an empty
agent, or a negative/non-numeric cost are validation errors.

Default template:
  harbor run --agent {agent} --model {model} --dataset {dataset} --task {task} --work-dir {work_dir} --max-trial-cost-usd {cost}

Modes: --dry-run prints the built command and runs nothing;
--mock reports a simulated pass and runs nothing; otherwise the
command is executed with subprocess (no shell).

Exit codes:
- 0: dry-run/mock ok, or agent command exited 0
- 1: agent executable not found, timed out, or exited non-zero
- 2: validation error (bad cost, empty agent, unresolved placeholder,
     missing task file when --task-path is given, bad --timeout)

## Tasks
- [x] terminal_bench_adapter.py with --help, --json, --dry-run, --mock
- [x] README.md with usage, example, exit codes, untested limits
- [x] self_test.py with temp fixtures (one sample task, dry-run/mock/real)
- [ ] Host run of python3 self_test.py; no pass claimed here

## Untested / not confirmed
- Untested: live Harbor/Terminal-Bench CLI flag names; template is configurable for this reason.
- Untested: real benchmark scoring/reward parsing (none attempted).
- Not run here: python3 self_test.py was not run by this step.

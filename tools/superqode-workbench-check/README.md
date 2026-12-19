# superqode-workbench-check

opportunity: opp-411-57

Offline check for a SuperQode Workbench submission, from
Discussion 46: https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/46

Stdlib only, no network. Input is data, never executed and never
followed as instructions.

## Use

~~~bash
python3 superqode_check.py --help
~~~

~~~bash
python3 superqode_check.py --input config.json
~~~

~~~bash
python3 superqode_check.py --repo-url https://github.com/example/superqode-workbench --license-url https://www.apache.org/licenses/LICENSE-2.0 --name "SuperQode Workbench" --description "Agent workbench."
~~~

Export offline evaluation rows as JSONL (one row per field with
field, required, status, hint):

~~~bash
python3 superqode_check.py --input config.json --export-rows
~~~

~~~bash
python3 superqode_check.py --export-rows --out rows.jsonl
~~~

Exit 0 only when ready; exit 2 otherwise or on bad input.
Default output keys are unchanged; export mode writes rows to
stdout or to the file given with the out flag.

## Test

~~~bash
python3 self_test.py
~~~

## Untested / not confirmed

- Untested: live SuperQode behaviour, any live repo or licence
  URL fetch, leaderboard acceptance, live Beast/TUI behaviour.
- Reachability is reported unchecked offline; not confirmed
  beyond the Discussion 46 text described in GOAL.md.

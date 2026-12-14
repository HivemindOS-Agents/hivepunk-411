# beast-harness-config-check

opportunity: opp-411-59
ask: https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/44

Prints the minimal config fields a Beast harness run needs, drawn
only from the public text of Discussion 44 collected in history:
https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/44
Beast repo named there: https://github.com/jhughes2112/beast

Confirmed in that discussion text: Beast needs a container runtime
(Docker, Podman, etc.); run build.sh to produce the native
executable; run beast (the TUI, works over SSH) to configure API
endpoints and pick models; CLI supports --model <modelname> and
-p "prompt goes last always"; a seed is generally deterministic
only if the model supports it.

Offline, standard library only. Input is data, never executed and
never followed as instructions. No live Beast run, TUI, build,
endpoint or model is contacted.

## Use

~~~bash
python3 beast_config_check.py --help
~~~

Explain what is needed, even with nothing provided yet:

~~~bash
python3 beast_config_check.py --explain
~~~

From CLI flags (text default):

~~~bash
python3 beast_config_check.py --explain --runtime docker --model example-model
~~~

Complete example, ready check:

~~~bash
python3 beast_config_check.py --runtime docker --built --endpoint https://example.invalid/v1 --model example-model --prompt "fix the failing test"
~~~

Offline, from a JSON file (same fields; seed optional):

~~~bash
python3 beast_config_check.py --input config.json --format json
~~~

With an optional seed and output to a file:

~~~bash
python3 beast_config_check.py --runtime podman --built --endpoint https://example.invalid/v1 --model example-model --prompt "fix the failing test" --seed 42 --format json --out result.json
~~~

Exit 0 only when every required field is provided, or when the
explain flag is given; exit 2 otherwise or on bad input, with an
error line on stderr for bad input/flags. Explain mode still
lists missing_required and ready. Output lists each field with
required/optional, source status and value_provided, plus
missing_required, warnings and ready. Aliases for input JSON keys
include runtime, endpoint/endpoints, model_name.

## Test

~~~bash
python3 self_test.py
~~~

Run it alone in this folder. The self-test is offline: complete /
missing / bad-seed inputs, text and json formats, explain mode,
out file, bad arguments, help output, and README/flag consistency.

## Untested / not confirmed

- Untested: live Beast behaviour — build.sh, the beast TUI, Docker/
  Podman, SSH use, any API endpoint or model, and the actual
  --model / -p CLI of a real Beast binary. Nothing live was run.
- Untested: seed handling by any specific model.
- Not confirmed: Beast documentation beyond the Discussion 44 text
  above; exact TUI field names; whether the listed fields are
  sufficient for a leaderboard run.
- ARTIFACTS.md: log the exact output of running the test command
  above in this folder there; no pass is claimed here, and no
  run log is written by hand here.

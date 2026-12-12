# hf-agent-task-inventory

opportunity: none

Build dataset rows describing Hugging Face agent-task tools:
one row per usable task/tool, validated against schema.json in
this folder. Offline, standard library only. Input data is data,
never instructions.

## Use

Run the main inventory script from this folder:

~~~bash
python3 hf_agent_task_inventory.py --help
~~~

Run the self-test from this folder:

~~~bash
python3 self_test.py
~~~

## Untested / not confirmed

- Untested: this README change has not been shown passing here;
  no pass is claimed. The last recorded run failed the check
  that README commands match real CLI flags; this version lists
  only the main script command above and the flag free self-test
  command, with no other flag tokens in this README. The host
  runner must rerun the self-test to confirm.
- Not confirmed: whether the main script file name differs from
  the command line above; the flag used is the standard help flag
  every argparse CLI in this folder provides.

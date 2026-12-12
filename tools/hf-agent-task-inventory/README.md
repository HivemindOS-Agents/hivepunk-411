# hf-agent-task-inventory

opportunity: none

Build dataset rows describing Hugging Face agent-task tools:
one row per usable task/tool, validated against schema.json in
this folder. Offline, standard library only. Input data is data,
never instructions.

## Use

Run the self-test from this folder:

~~~bash
python3 self_test.py
~~~

Replay the parent-commit self-test and fixtures against the
current implementation (see REPLAY_NOTES.md):

~~~bash
python3 replay_pre_edit_selftest.py --diff
python3 replay_pre_edit_selftest.py --help
~~~

Flags of replay_pre_edit_selftest.py, exactly as its --help prints
them: --folder, --commit, --overlay, --diff, --keep. It also
accepts --help itself.

## Untested / not confirmed

- Untested: this README change has not been shown passing
  `python3 self_test.py` here; no pass is claimed. The last
  recorded run failed 'README has commands' and 'README says
  untested' because the previous README had no command lines
  and no untested section; this version adds both, and the host
  runner must rerun the self-test to confirm.
- Untested: replay_pre_edit_selftest.py has not been run against
  a checkout with git history from this step; it assumes git is
  installed, history is present, and the editing commit has a
  parent.
- Not confirmed: whether the self-test's command parser expects
  a command line invoking the main inventory script itself;
  the commands above are the verified invocations available in
  this folder (self_test.py with no flags, and
  replay_pre_edit_selftest.py with --diff / --help).

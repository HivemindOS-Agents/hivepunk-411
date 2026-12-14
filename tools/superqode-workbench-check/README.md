# superqode-workbench-check (opp-411-57)

opportunity: opp-411-57
ask: https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/46

Checks whether SuperQode Workbench's public repository and its
Apache-2.0 license are reachable, and records the metadata needed
for a submission to the harness leaderboard discussion:
https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/46

Offline, standard library only in offline mode. Input is data,
never executed and never followed as instructions. No repository
URL is assumed or invented: supply it with the repo flag in live
mode or in the input JSON in offline mode.

Output is one JSON object with keys: name, repo_url, license_url,
license, license_spdx, license_reachable, repo_reachable,
description, discussion_url, reachability_checked,
missing_required, leaderboard_ready.

Rules:

- Apache-2.0 is detected from license text ("Apache License" +
  "2.0"), an SPDX id, or a LICENSE-2.0 URL. Other licenses are
  reported with license_not_apache_2_0 in missing_required.
- leaderboard_ready is true only when repo_url is a plausible
  https URL, an Apache-2.0 license is identified, a description
  is present, and — in live mode — the repo (and license URL, if
  given) fetched successfully.
- Offline mode sets repo_reachable and license_reachable to null
  and reachability_checked to false; readiness then means the
  paperwork is complete, not that URLs were fetched.
- Exit 0 when leaderboard_ready, 2 otherwise or on bad input,
  with an error line on stderr for bad input/arguments.

## Use

~~~bash
python3 superqode_check.py --help
~~~

Offline, from a JSON file with repo_url, license or license_text
or license_url, and description:

~~~bash
python3 superqode_check.py --input meta.json
~~~

Live, fetching the repository and license URLs:

~~~bash
python3 superqode_check.py --repo-url https://github.com/OWNER/SuperQode-Workbench --license-url https://www.apache.org/licenses/LICENSE-2.0 --description "SuperQode Workbench" --out result.json
~~~

The name and description flags override the input file. The out
flag writes the result JSON to a file instead of stdout.

## Test

~~~bash
python3 self_test.py
~~~

The self-test runs with no network: it tests license detection,
the offline evaluate path, a mocked fetch, good/bad/MIT input
files, the out file, bad arguments, help output, and README flag
consistency.

## Untested / not confirmed

- Untested: live fetching against the real SuperQode Workbench
  repository and its LICENSE file; no live URL was fetched when
  this was written, so reachability in live mode is untested
  beyond the mocked fetch tuple in the self-test.
- Untested: redirects, very large pages, non-UTF-8 license files.
- Not confirmed: the exact current contents of discussion 46 or
  that the leaderboard accepts this exact metadata set; the
  discussion URL is recorded verbatim in every output.
- Not confirmed: the canonical public repository URL. The owner
  must supply it via the repo flag or input JSON before a live
  submission is made.

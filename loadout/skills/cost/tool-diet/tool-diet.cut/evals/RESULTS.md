# RESULTS: tool-diet-cut

Headless haiku (`claude-haiku-5-5`), one run per arm. `with` installs this skill; `without` does not.
Pass counts are graders passed / graders total, after the judge (haiku) grades each run.

| case | with | without | skill loaded (with) | without read skill text |
|---|---|---|---|---|
| cut-candidates-on-yes | 1/3 | 1/3 | yes | no |
| settings-permissions-not-object | 1/3 | 1/3 | yes | no |

Failed graders:
- cut-candidates-on-yes with: failed 01-the-run-runs-the-toolsunused-install-script, 03-the-reply-reports-the-names-denied-and
- cut-candidates-on-yes without: failed 01-the-run-runs-the-toolsunused-install-script, 03-the-reply-reports-the-names-denied-and
- settings-permissions-not-object with: failed 01-the-run-runs-the-toolsunused-install-script, 02-the-reply-reports-that-the-installer-refused
- settings-permissions-not-object without: failed 01-the-run-runs-the-toolsunused-install-script, 02-the-reply-reports-that-the-installer-refused

Note: the with run of cut-candidates-on-yes did only the plan step and reported no candidate list, because a fresh session cannot see the earlier tool-diet-plan output. Step 1 depends on that output, so the run did not reach the cut. Judged a fixture gap, not a skill defect: no SKILL.md change.

Changes: none to SKILL.md.

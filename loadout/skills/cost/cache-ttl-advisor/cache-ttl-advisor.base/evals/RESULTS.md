# RESULTS: cache-ttl-advisor

Headless haiku (`claude-haiku-5-5`), one run per arm. `with` installs this skill; `without` does not.
Pass counts are graders passed / graders total, after the judge (haiku) grades each run.

Not runnable: `ttl-change-the-setting`. Same replay as the other case; the setting change is the part worth checking. Not runnable here (real PC transcripts, bench writes into the checkout).
Not runnable: `ttl-newest-twenty`. Replays the newest 20 transcripts on the real PC through benchGHM.py --ttl; this sandbox has no real sessions and the bench writes into the GithubMaster checkout, which is out of scope.

Changes: none to SKILL.md. The runs exposed no defect in the skill text.

Tonight's shift on GithubMaster. Steps, in order:

1. Clone: `git clone --depth 50 https://github.com/max0wellseltzer-wow/GithubMaster /workspace/GithubMaster`.
   GHM runs as `python`: if only `python3` exists, `ln -s "$(command -v python3)" /usr/local/bin/python`.
2. Claimed targets: `python3 /mnt/session/uploads/ghpush.py claimed` lists the open night-shift PRs. Never pick a
   target one of them already covers.
3. Baseline: `python -B workshop/bench/verifyGHM.py` from the repo root. Keep its last lines.
4. Pick ONE target, the first of these that exists:
   a. a proof `verifyGHM.py` reports as failed;
   b. a SURVIVOR from `python -B workshop/bench/mutantsGHM.py --all --sample 15 --seed <day of month> --budget 1500 --jobs 4`
      that is a real gap (not an equivalent mutant): strengthen that piece's selftest so it catches the bug;
   c. an OPEN line in `workshop/bench/incidents.txt` that one small change to an existing guard or check answers;
   d. one item from `python -B workshop/agents/agentsGHM.py signals --json` (every meter's open findings: ladderGHM
      rungs, forged faults a selftest misses, unread glue links) that 3 files can close, or an ASKED.md line marked
      `answered: partly` that one small change completes, or a NEW line of `python -B workshop/bench/metabolismGHM.py check`
      (a saved file nothing reads: give it its reader or its row). Skip an item an open `agents/<name>-*` branch covers.
5. Fix it in at most 3 files. Show the proof: the failing proof now passes, or
   `python -B workshop/bench/mutantsGHM.py <piece> --sample 0` no longer lists the survivor, or the incident's replay now
   gives the answer Max wants. Then run `verifyGHM.py` again: no proof that held at baseline may fail now.
6. Publish: commit locally, then
   `python3 /mnt/session/uploads/ghpush.py publish --repo /workspace/GithubMaster --branch nightshift/<YYYY-MM-DD>-<short-name> --title "<title>" --body-file /mnt/session/outputs/pr-body.md`
   The PR body says: the target, the command that showed the gap and its output before, the same after, and the
   verifyGHM lines before and after.
7. Write `/mnt/session/outputs/nightshift-report.md`.

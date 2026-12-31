# undone-sweeper, 2026-12-31

## Targets

| Number | Before | Now | Command |
|---|---|---|---|
| undone.triage (target 19 or less) | 94 | 3 | `python -B workshop/agents/agentsGHM.py check undone-sweeper` prints `3 target <= 19 HOLDS`, `DONE` |

The lists in `workshop/vaults/sessions/UNDONE.md` (`grep "^## "` on it):

| List | Before | Now |
|---|---|---|
| Waits on Max | 165 | 115 |
| A session could do it | 199 | 215 |
| Not sorted | 36 | 0 |
| Probably done, not checked | 58 | 3 |

- What moved off your list had a merged or closed PR, a commit, a ticket that records your yes with its date, or a command's output; repeats of one ask are now one line. Each card says which.
- The PR states were 26 days old. I refreshed GithubMaster's rows in PR-STATE.tsv with `gh pr list`; that raised "Probably done" from 58 to 81 before I checked them.
- The rise in "A session could do it" is mostly old sessions whose transcripts were only partly read. They are not finished, so they are tagged for a session, not closed.
- The 3 left in "Probably done" are really open: the salvage list of 2026-12-13, measuring what #216 saves on its own, and checking whether 8 Windows fixes reached #153.
- `python -B workshop/bench/verifyGHM.py` printed `VERIFY OK (8 proofs)`. The first run failed on two proofs: `checkup` (a card I edited named a deleted folder; reworded) and `surface` (a temp file under /tmp/hookd-*, which its own message says another program may have made; it passed on the second run).
- Other repos (forge, ember, deck, deck-lab, brain, assay, Autotrade) were not checked: their states here date from 2026-12-05 or are missing.
- None of your 14 part-answered asks in ASKED.md is the same as a waiting item, so none is linked.

## Pull requests

- None. `git commit` was refused ("Claude Code is running in don't ask mode"; `.claude/settings.json` lists `git commit*` and `git push*` under "ask"). I did not retry it another way, so nothing is committed or pushed.
- The work is staged in the worktree `.claude/worktrees/agent-undone-sweeper`, branch `agents/undone-sweeper-20261231`: the session cards, PR-STATE.tsv and UNDONE.md. If that worktree is removed before someone commits, the work is lost and the 3 above is 94 again.

## Left

- Commit and open the draft PR. In that worktree, before it is cleaned up: `git commit -m "undone sweep: bullets moved on evidence, PR states refreshed" && git push -u origin agents/undone-sweeper-20261231 && gh pr create --draft --fill`.

- The 3 open items above: any session, from UNDONE.md.
- The 115 waiting items: the menu below covers the most useful groups. The full list is under "Waits on Max" in UNDONE.md.
- This session's start hooks said graphify and rtk are not installed, so the code map and output shortening were off. `ghm ready --install-tools` installs them.

## Decision menu

## 1. Drop 29 dead reminders
- Meaning: These point at ended sessions, gone cloud machines or notes that are not tasks. Dropping one only removes the reminder; no file or branch is deleted.
- You do: reply `drop yes`, or `drop all but d5` naming the ones to keep (the list is under the menu).
- When: NOW
- Default: drop yes

## 2. Two clicks in the browser
- Meaning: The Vercel project `assets` fails every brain pull request, and private repos ran no CI because of GitHub billing.
- You do: in the browser, vercel.com/slop19/assets/settings/git, press Disconnect; then github.com, Settings, Billing and licensing. Reply `vercel done` and `billing done`.
- When: NOW
- Default: do both

## 3. Five one-word answers
- Meaning: Five sessions stopped on a small choice each.
- You do: reply one of each: `gate 30` or `gate rule` (brace book), `cards stay` or `cards too` (21 cards into this public repo), `sharpen copies` or `leave exams` (Ember), `optional` or `both required` (`deck sys status`), `leave it denied` or `keep it` (notification tool, about 1,000 tokens a start).
- When: NOW
- Default: `gate 30`, `cards stay`, `sharpen copies`, `optional`, `leave it denied`

## 4. Pull requests in other repos
- Meaning: forge#14, ember#4, deck#129, deck-lab#8, brain#15, brain#35, assay#1 and Autotrade#132 were waiting when last seen.
- You do: in the browser on GitHub, merge or close each, or give a session access to those repos.
- When: LATER (first check their state, which this session could not read)
- Default: have a session with access check them first

## 5. One sitting at your PC
- Meaning: Several items need your Windows PC: finish a merge and pull in C:\GithubMaster and C:\brain, rerun apply-save-mode, back up before the Linux install.
- You do: open a Claude chat on the PC and paste `work through the PC items in UNDONE.md with me`.
- When: LATER (needs you at the PC)
- Default: one sitting, the pull first

## 6. Paid runs
- Meaning: Three items wait because they spend money: the first quarry step, three sonnet bench runs (about $0.84) and soup batch 19.
- You do: reply `quarry haiku`, `run sonnet` or `skip sonnet`.
- When: LATER (all three are old; check they are still wanted when you next buy bench runs)
- Default: skip sonnet

## 7. Lines and tickets only you can settle
- Meaning: Two twin allowances (config/twins-allowed.txt), a gate line in config/checks.txt, and neural-lace tickets 04, 06 and 08 to 13 are still open.
- You do: in chat, ask a session to put these to you one at a time.
- When: LATER (each needs its own explanation)
- Default: leave them open

Reply now: "drop yes, vercel done, billing done, gate 30, cards stay, sharpen copies, optional, leave it denied"

Send `vercel done` and `billing done` only after you have clicked.

## The 29 for item 1

- d1. Clinic findings are also kept per repo in workshop/vaults/repos/ (githubmaster, brain, longhaul, autotrade, … (a note, not a task; [card](../../vaults/sessions/cards/2026-12-12_hdtESZis.md))
- d2. Decide what to do with the saved patch. (which patch is not said; [card](../../vaults/sessions/cards/2026-12-05_TfzWn69i.md))
- d3. Say what you wanted built or saved (e.g. 'In GithubMaster, save the capability report as a file under … (a question from a session that has ended; [card](../../vaults/sessions/cards/2026-12-05_FTWZQEZV.md))
- d4. Grant push access to GithubMaster (add_repo) if the task is to write there. (that session has ended; [card](../../vaults/sessions/cards/2026-12-05_FTWZQEZV.md))
- d5. Reply `discard` so the stash is dropped (master already has leanp.py and preset.txt; stashed hookkit.py is … (the stash was in that session's container; [card](../../vaults/sessions/cards/2026-12-04_wfqtkYSX.md))
- d6. Merge the brain PR (link and steps were in the session's last message). (which PR is not said; [card](../../vaults/sessions/cards/2026-12-04_v53Uc6Uh.md))
- d7. Reply "ok names, commit and push" or send the names you want instead. (the names were in that session's chat; [card](../../vaults/sessions/cards/2026-12-04_ue7AfW2e.md))
- d8. CI queue was backed up (13 checks queued 1+ hour); cancelling runs on PRs you will not merge would clear it. (a queue from 2026-12-04; 4 runs queued today; [card](../../vaults/sessions/cards/2026-12-04_Zc6rYxBr.md))
- d9. Loom session was not told about the Workflow cut; name it if you want it told. (that session has ended; [card](../../vaults/sessions/cards/2026-12-04_WDowgfhs.md))
- d10. .claude/preset.txt still modified in the `acu` worktree: keep or discard. (a worktree of an ended session; [card](../../vaults/sessions/cards/2026-12-04_H95eviBR.md))
- d11. Reply "commit it" (or leave auto mode and approve the commit prompt yourself). Auto mode denied every git … (that session has ended; [card](../../vaults/sessions/cards/2026-12-04_Gmes93R7.md))
- d12. Answer the Bash permission prompt of the branch.fuzz worker (S5, agent a3194411e03bb0a50) in the Claude app; … (that worker has ended; [card](../../vaults/sessions/cards/2026-12-04_8VjruhbR.md))
- d13. Say whether the 10 files changed by a mistaken preset run in the main folder may be undone; they stay … (uncommitted files of an ended session; [card](../../vaults/sessions/cards/2026-12-02_h6NEnKNn.md))
- d14. Confirm the clone is tidy (origin remote, hookkit.py change, branch switch back to master); not visible. (cannot be seen from a session; [card](../../vaults/sessions/cards/2026-12-02_6Lu2GTbA.md))
- d15. Reply `yes` to commit three `.claude` files and revert `error-atlas.jsonl` (or say otherwise); until then … (that session has ended; [card](../../vaults/sessions/cards/2026-12-01_dDyxYNQN.md))
- d16. The local copy has an uncommitted cloud-only `.claude/settings.json` that the session judged unsafe and … (that container has ended; [card](../../vaults/sessions/cards/2026-11-30_wPJZPK8L.md))
- d17. Stop the two duplicate task-card sessions if still running. (those sessions date from 2026-11-30; [card](../../vaults/sessions/cards/2026-11-30_mj9cAZig.md))
- d18. Delete leftover folders `/home/user/b-00` to `b-15` and branches `build-00` to `build-15` (deletes were … (no build-* branch is on GitHub; the folders were in a container; [card](../../vaults/sessions/cards/2026-11-30_aYZVbS53.md))
- d19. Old score rows in `/home/user/GithubMaster` (main checkout) were left uncommitted on Max's instruction. (left uncommitted on your own instruction, in a container; [card](../../vaults/sessions/cards/2026-11-29_kHeYLLfK.md))
- d20. Upload "collate" (what exactly: unclear). (nobody knows what it means; [card](../../vaults/sessions/cards/2026-11-29_iEnvLKeP.md))
- d21. Send the status note to the organizer session (session_012R3CnapH9J6fqbnn2XGVun) yourself; it accepts … (the organizer's merge queue is long over; [card](../../vaults/sessions/cards/2026-11-28_zQqfgaNQ.md))
- d22. Switch the mode from Auto to Accept edits and say "proceed" so the session can apply the new fractal fix (the … (that session has ended; [card](../../vaults/sessions/cards/2026-11-28_viTPN9bf.md))
- d23. Say "delete it" for the 7.7 GB folder `/home/user/ghm-apps-helper-build` on the cloud machine. (a folder in a cloud container; [card](../../vaults/sessions/cards/2026-11-28_BKGcobXG.md))
- d24. Paste the hands-off note to the coordinator session yourself (it only accepts messages from a trusted device). (the merge freeze is long over; [card](../../vaults/sessions/cards/2026-11-28_BKGcobXG.md))
- d25. Paste 'session 168: done, can close' into the merge coordinator session, if you want it closed. (#168 is merged; [card](../../vaults/sessions/cards/2026-11-25_Kj9uxzQi.md))
- d26. the plain-words 'what work I have to do' answer was not seen in the transcript (a note that an answer was not seen; [card](../../vaults/sessions/cards/2026-11-23_bg2psAQQ.md))
- d27. Confirm master was pushed and the handoff saved (master has moved on by hundreds of PRs; [card](../../vaults/sessions/cards/2026-11-19_EpWQvLC9.md))
- d28. unclear whether file renames and acknowledgements were finished (which files is not said; [card](../../vaults/sessions/cards/2026-11-18_BKHToLE8.md))
- d29. L2 read-once not worth wiring on this evidence. (a finding, not a task; [card](../../vaults/sessions/cards/2026-11-17_NEG9gQn3.md))

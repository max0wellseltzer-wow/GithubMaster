# undone-sweeper, 2026-12-31

**The card edits are NOT committed, NOT pushed, and there is no pull request.** This session runs in "don't ask"
mode and `.claude/settings.json` puts `git commit` and `git push` on its "ask" list, so the commit was denied. I did
not try another way round. See item 1 below.

## Targets

| Number | Before | Now | Command |
|---|---|---|---|
| undone.triage (target <= 19) | 94 | 1 | `python -B workshop/agents/agentsGHM.py check undone-sweeper` |
| Waits on Max (no target) | 165 | 114 | `grep -n "^## " workshop/vaults/sessions/UNDONE.md` |
| Not sorted | 36 | 0 | same |
| Probably done | 58 | 1 | same |

The "now" values come from the uncommitted worktree.

`python -B workshop/bench/verifyGHM.py` printed `VERIFY FAILED: gate`: `SELFTESTS FAILED (1 of 769):
kits/reflex/moments/moments.base/install.py` and `MOMENTS FAILED: moments.json is not what the rows and the pieces
say`. My changes are only in `workshop/vaults/sessions/` and this report, so I believe it fails without them; I did
not run it on a clean checkout.

## Pull requests

None.

## What changed in the worktree

- Waits on Max: 33 closed on evidence (merged or closed PR, commit, command output, a recorded answer), written in
  brackets on each bullet. 20 were the same wait as another card and point to the card that keeps it. 2 were cut
  down to what is still left.
- Two of those 33 rest only on what the card says: "Max later said it was done" (email privacy, 2026-11-30) and a
  permission prompt "later answered in the app" (2026-11-27).
- Not sorted: 33 moved to Done as "dropped", 3 tagged for a session. 23 of the 33 were notes saying a transcript was
  only partly read. Those cards may be missing older asks.
- Probably done: 58 checked, then 15 more that appeared after refreshing `PR-STATE.tsv` (GithubMaster rows only).
- 4 bullets were rewritten to say only what is still open, without the merged PR's `#` number (the originals are in
  Done). With the number, `collect.py` would file them as "probably done" again.

## Left

- Save the work: item 1.
- The one "probably done" item is the salvage list on card 2026-12-12_hdtESZis. It still holds open choices, so it
  stays. Next step: a session splits it into one bullet per choice.
- Other repos (brain, forge, ember, deck, Autotrade, assay) were not checked. Their PR states date from 2026-12-05.
- The agent brief asks for `[session]`; `collect.py` only reads `[claude]` and `[max]`, so I used `[claude]`.
- Proposed for `collect.py` (a meter, not edited): let a card mark a bullet "checked, still open" so that naming a
  merged PR does not put it back in "probably done".
- One wait matches an ask in `workshop/maps/ASKED.md`: the `safe` and `plain` stacks with no bench rows belong to "I
  want to find the best preset or stackable combo to always load" (answered partly).

## Extra

None.

## Your decisions

The full list of 114 is in `workshop/vaults/sessions/UNDONE.md` once saved. These are grouped.

## 1. Save this sweep, and let agents commit
- Meaning: the agents are told to commit and open a PR, but their permission mode refuses both, so this work is lost when the runner closes. The session log keeps every script I used.
- You do: on github.com, open Actions, the agents run, download the artifact `agent-undone-sweeper`, give it to a session and type `replay the undone sweep from this log, and fix agent commits`
- When: NOW
- Default: yes, within 30 days (the artifact expires then). The replay order is dump.py, prstate.py, apply.py, collect.py, dump.py, apply2.py, collect.py; I have not tested a replay.

## 2. Three website fixes
- Meaning: a broken Vercel project was failing brain PRs, private repos could not run CI for lack of payment, and a real API key may sit in a plain variable.
- You do: vercel.com/slop19/assets, Settings, Git, Disconnect; github.com Settings, Billing; in the "GithubMaster research" environment settings, check `CONSOLE_API_KEY`
- When: NOW
- Default: do all three. None was re-checked today.

## 3. Drop these old reminders?
- Meaning: these wait on sessions that ended, or are notes and not decisions. Dropping only removes the reminder; I did not check whether the old cloud machines still hold the files.
- You do: reply `drop a b c d e`, or name the letters
  - a. prompts to ended sessions: "commit it", "ok names", switch to Accept edits, the branch.fuzz prompt, "yes" to commit three .claude files
  - b. notes to pass to the organizer and coordinator sessions
  - c. leftovers on old cloud machines: a stash, 10 changed files, `preset.txt` and `settings.json` edits, `b-00` to `b-15`, old score rows, a 7.7 GB folder
  - d. notes, not decisions: clinic findings location, the 20k meter gap, telling Loom, L2 read-once, two answers not seen, "collate"
  - e. asks with no clear target: a saved patch, "what did you want built", push access
- When: NOW
- Default: drop all five. Unpushed work (commit `c9fd52fc`, the `/claude-usage` branch, `zen-turing-4eunjn-v2`) is in none of them and stays.

## 4. Short answers about bench runs and settings
- Meaning: eight yes-or-no choices that each block a small piece of work or a small spend.
- You do: reply with the words in the default, changing any you like
- When: NOW
- Default: `gate 30, no cards, no quarry, leave exams, optional, skip sonnet, no lean, leave it denied` (nothing spent, nothing made public)

## 5. Merge or close PRs in other repos
- Meaning: finished work in your other repos was waiting for your click.
- You do: on github.com open forge#14, ember#4, deck#129, deck-lab#8, brain#15, brain#35, Autotrade#132, assay#1 and the word-math PR in brain, then merge or close each
- When: NOW
- Default: merge what you still want. Their current state is unknown to me.

## 6. One sitting at your PC
- Meaning: many cards wait on `C:\GithubMaster` and `C:\brain`: unfinished merges, pulls, Windows test errors, app settings.
- You do: in PowerShell run `git status -sb` in both folders and paste the output into a new session
- When: LATER (needs you at the PC)
- Default: do not run the commands on the old cards first; they are a month or more old.

## 7. Bigger choices
- Meaning: design choices and plans that need a conversation: neural-lace tickets 04, 06, 08 to 12 and its rename, preset contents, stacks with no bench rows, where the skill library lives, and whether the Linux install and backup still happen.
- You do: reply `walk me through the choices` in a new session
- When: LATER (each needs its own explanation)
- Default: ask about the Linux backup first, then the preset contents.

Reply now: "replay the undone sweep and fix agent commits; drop a b c d e; gate 30, no cards, no quarry, leave exams, optional, skip sonnet, no lean, leave it denied"

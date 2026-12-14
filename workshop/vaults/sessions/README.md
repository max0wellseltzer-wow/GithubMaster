# workshop/vaults/sessions: every past Claude session, saved and mined

Why: Max wants no session's work forgotten. Each past session gets one short card. The cards feed one list of undone work.

## What is here
| File | Holds |
|---|---|
| `UNDONE.md` | START HERE. Every undone item from every session: waits on Max / a session could do it. Generated. |
| `AT-RISK.md` | Sessions whose machine still holds work not pushed to GitHub. Save these first. Generated. |
| `SESSION-META.tsv` | Per session: repos, branches, unpushed flag, last summary (from the session record). |
| `INDEX.md` | One row per session: date, status, repo, title, link to card. Generated. |
| `LOST-BRANCHES.md` | Branches whose commits never reached master, judged LOST / ALREADY-IN / STALE. |
| `cards/<started>_<last 8 of id>.md` | One card per session: Asked, Done, Left undone, Ideas worth keeping, Lessons. |
| `PR-STATE.tsv` | State of every PR in both repos (merged / closed / open / open-draft), so UNDONE.md can flag items that are probably done. |
| `collect.py` | Rebuilds `INDEX.md` + `UNDONE.md` from the cards. |
| `SWEEP.md` | How the weekly sweep mines new sessions (the steps a scheduled session follows). |

## Weekly sweep
A scheduled task in Max's Claude account ("GithubMaster session sweep (weekly)", Sundays 04:17 UTC) starts a fresh session that follows `SWEEP.md`. It is not in this repo; see or stop it at claude.ai/code under scheduled tasks.

## Use
- Find a topic: `grep -ril "<word>" workshop/vaults/sessions/cards`
- After editing cards: `python -B workshop/vaults/sessions/collect.py`
- Ids already carded: `python -B workshop/vaults/sessions/collect.py --ids`
- Finished an undone item: edit its card, move the bullet from "Left undone" to "Done", rerun collect.py.

Cards are made from each session's own messages and final answers (not every tool call). They can be wrong; the card names the session id so the full transcript can be checked.

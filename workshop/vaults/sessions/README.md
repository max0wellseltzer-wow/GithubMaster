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
| `asks.py` | "What waits on Max" as a short menu he answers with one line (`menu`), and that line filed as answers (`answer`). |
| `ANSWERS.tsv` | Max's answers, one row each: key, answer, by, at, via, menu. `collect.py` joins it like `PR-STATE.tsv`. No card is edited by it. |
| `SWEEP.md` | How the weekly sweep mines new sessions (the steps a scheduled session follows). |

## Weekly sweep
A scheduled task in Max's Claude account ("GithubMaster session sweep (weekly)", Sundays 04:17 UTC) starts a fresh session that follows `SWEEP.md`. It is not in this repo; see or stop it at claude.ai/code under scheduled tasks.

## Use
- Find a topic: `grep -ril "<word>" workshop/vaults/sessions/cards`
- After editing cards: `python -B workshop/vaults/sessions/collect.py`
- Ids already carded: `python -B workshop/vaults/sessions/collect.py --ids`
- Finished an undone item: edit its card, move the bullet from "Left undone" to "Done", rerun collect.py.
- Max asks what waits on him: `python -B workshop/vaults/sessions/asks.py menu` and show him the output. Do not read `UNDONE.md` for that. More: `menu -n 20`; the next ones: `menu --from 8`.
- Max typed the menu's reply line: `python -B workshop/vaults/sessions/asks.py answer "<his line>" --transcript <this session's transcript file>`, then collect.py, then commit `ANSWERS.tsv` and `UNDONE.md`.

## Answers (asks.py)
- The menu is made by code from the cards: 7 items by default, each with what it means (the bullet's own words), what Max does, NOW or LATER, the default (`later`) and its kind. It ends with one reply line.
- One menu holds 99 items at most (`-n`). `--from K` starts at place K of the list, so every waiting bullet is in some menu. Items are numbered from 1 in every menu.
- Kind `anywhere`: any session can act on the answer. Kind `origin session only`: the bullet's words (stash, uncommitted, a cloud folder...) or `SESSION-META.tsv` say the act needs things only the asking session's machine holds. The menu prints that session's link; an act answer for it is not written here, and `collect.py` never lists it under "a session can do it now".
- Reply line: `ask-3fa2c1: 1 remove archived; 2 01 yes; 3 later`. The first word names the menu, so a bare `01 yes` is never read as a reply. An item ends at `;` or at a new line, so one answer per line works too. A comma does not end an item: a reply where a comma, a menu number and a word follow an answer (`1 yes, 3 later`) is refused whole. A `;` always ends an answer, so free text cannot hold one.
- `later`, `done`, `forget` alone mean: ask again, I did it, forget the bullet. `forget` does not do what the bullet names; `answer` says so when it files one. The word is `forget`, not `drop`, because bullets ask for acts like "drop the stash": `2 drop` is an answer to the bullet (an act, re-confirmed before it is done), `2 forget` only takes the bullet off the list.
- `later` keeps the bullet in "Waits on Max" and puts it at the back of the list for 7 days (counted from the date of the answer), so the next menu moves on. After that it is back in its place. The menu says how many are at the back and from which place; `menu --from` shows them sooner. The reply line the menu prints is all `later`: typed as it is, it puts the shown items at the back for 7 days.
- An answered bullet leaves "Waits on Max" for "Max answered: a session can do it now", "Max says done" or "Forgotten by Max". A session that does an answered item then edits its card as for any item (move the bullet to Done).
- Filed wrong: Max types `ask-3fa2c1: undo` (the name of the menu he answered) as one whole message, and a session gives it to `answer`. Every answer that reply filed is taken back and the bullets wait again. `answer` prints that line each time it files rows, and names each bullet beside its answer so a slip shows.
- An answer (or a bullet) that holds discard, delete, remove or drop is shown as "Max answered on DATE in session S: re-confirm with Max before the act". The row is a record of what Max said, not his consent to the session that acts (CONSTITUTION article 12).
- `answer` takes a line only when it is one whole message that the transcript named marks as sent by the user (`origin: human`). No transcript, or the line only in a tool result, a skill body or a machine-made prompt: refused, nothing written. A transcript with no origin marks at all (an older format) is refused whole, because there a typed message cannot be told from a machine-made prompt. The app's own canned "please continue" message carries the human mark too; it does not start with a menu name, so it files nothing. This stops accidents and pasted-in text. It does not stop forgery: a session with a shell can write a transcript file or a row.
- A row in `ANSWERS.tsv` with fewer than 5 tab-separated fields answers nothing. `collect.py` counts such rows in the line it prints and lists them at the end of `UNDONE.md`; the menu says so too.
- Not checked: how a line typed while a turn is still running is recorded. If such a line is refused, type it again after the turn.
- Not checked: transcripts written on Max's PC. The origin marks were seen only in cloud session transcripts; if a PC transcript has none, `answer` refuses there and Max answers in a cloud session.
- Other sessions see an answer only after the commit with `ANSWERS.tsv` is merged. That merge is a second act for Max.
- Not built: sending the items to Deck's inbox and reading Deck's answers back (owed).

Measured 2026-12-18 on this vault (192 cards): 152 bullets wait on Max; code calls 22 "origin session only" and 130 "anywhere"; 21 name their own reply words. The default menu (7 items) is 5,336 bytes beside `UNDONE.md` at 85,246; `-n 20` is 14,512; the most one menu shows, 99 items, is 65,479. These sizes are with brain's lint found; with no brain checkout the menu's second line says the lint was skipped and the default menu is 5,380. No card holds an `ask-` menu name today.
On a scratch copy of the vault the same day: one typed message with 7 answers, one per line, took 3 bullets out of "Waits on Max" (2 answered, 1 done), put 3 `later` at the back and did not write 1 origin-only act; no card changed; `ask-1e37d0: undo` then took the 6 rows back and every group was as before. The menu's own all-`later` line put its 7 items at places 146 to 152: none in the 99-item menu, all 7 in `menu --from 146`. The reply lines the 40-item and 99-item menus print (401 and 991 letters) were filed whole. Not measured: whether Max answers faster, and tokens saved.
Read by hand on 2026-12-12 (one session's reading, not a second opinion, not redone since): of the 22 called origin-only, 18 look right, 2 are unclear and 2 look wrong (a "then commit" step any session could do; repos on Max's PC). Of the 21 with reply words (10 origin-only, 11 anywhere), the kind looks right for 16 and is unclear for 5. The other 119 called "anywhere" were not read by hand, so missed origin-only items are not counted.

Cards are made from each session's own messages and final answers (not every tool call). They can be wrong; the card names the session id so the full transcript can be checked.

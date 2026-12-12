I couldn't check any of the AHE-side claims: the folder the note uses as their source isn't in this checkout. The `--level`, `bet` and `settle` features the note marks **built** match the code in `workshop/bench/evolveGHM.py`, with one condition and two small gaps. Most of the claims about GithubMaster's existing tools are NOT CHECKED.

## Sources I couldn't reach (all AHE claims are NOT CHECKED)

MAP.md:5 says AHE paths are relative to `brain/harnesses/agentic-harness-engineering/`. Neither that folder nor `brain/harnesses/` exists here (read attempts returned "File does not exist"). So every claim that cites an AHE file is **NOT CHECKED (source unreachable)**:

- `evolve_prompt.md`: the 7-component table, `:19-25`, `:103`, `:107-111`
- `change_manifest` `constraint_level`
- `skills/.../change-manifest-schema.json`
- `rollback-strategy.md:134`
- `evolve.py:2283-2311`, `:2295`, `:2327`
- `analysis/overview.md`, `analysis/detail/<task>.md`, `adb ask`, `compute_stats`, `evaluate_changes`, `type: rollback`, `iteration_N` tags, `LongTermMEMORY.md`
- "AHE rewrites `iteration_scores` on resume", "AHE's agent rolls back itself", "AHE scores pass rate only", "AHE assumes one run environment"

These are also unreachable:
- `21-syn.md:48` (cited at MAP.md:40). I tried `workshop/research/21-syn.md` and it doesn't exist; I found no other path. **NOT CHECKED**.
- The note names `evolveGHM.py` without a path. I found it at `workshop/bench/evolveGHM.py`, which matches `README.md:14` in the same folder. All citations below refer to that file unless stated.

## Claims marked "built", checked against `evolveGHM.py`

| # | Claim (MAP line) | Verdict | Source line |
|---|---|---|---|
| 1 | `--level` runs from `text` to `guard`, including `gate` and `guard` (19, 80) | SUPPORTED | :57 `"text": "words the model reads..."`; :62 `"gate": "a check that sends a session back until it passes (AHE: none; the Stop gate)"`; :63 `"guard": "a refusal before the action (AHE: none; a PreToolUse deny)"`. The "(AHE: none)" part is the author's own comment; I couldn't check it against AHE. |
| 2 | settle prints `PIVOT <q>` with the other levels (20) | SUPPORTED, with a condition | :270-272 `if len(levels) >= 2 and len(set(levels)) == 1: ... lines.append(f"PIVOT {q}: ... bet at another level: ...")`. It only fires after 2+ settled misses at the same level. |
| 3 | `diff --why <q>` prints each run's counts and transcript path, by version (28) | SUPPORTED | :138-142 loops over versions; :141 `{how_it_went(r)}`; :142 `r.get('transcript', '(no transcript)')`; :129 counts `turns, tool_calls, rereads, denials, compactions` |
| 4 | diff and settle warn when a question ran once (32) | SUPPORTED | :159 `"some questions ran once under a version: noise cannot show..."`; :264 `"a question ran once under a version: one run cannot show noise..."` |
| 5 | `bet` refuses without `--failed --cause --fix --fixes --risks --level` (38) | SUPPORTED | :180 `"REFUSED: a bet needs --piece, --level, --failed, --cause, --fix, --fixes and --risks"`. It also requires `--piece`, which the note leaves out. |
| 6 | a bet needs at least one risk (39) | SUPPORTED | :179 `if missing or not fields.get("fixes") or not fields.get("risks"):` |
| 7 | a bet is hashed (`lock`) and stamped with time and git HEAD; early rows of a new sha are named and not counted (40) | SUPPORTED | :195 `row["lock"] = hashlib.sha256(...).hexdigest()[:12]`; :365 `"t": time.strftime(...), "git": git_head()`; :164 `["git", "rev-parse", "HEAD"]`; :268 `f"{got['early_rows']} rows of a new version came before the bet: not counted"` |
| 8 | settle matches predicted with flipped and risks with regressed (41) | SUPPORTED | :221 `fixed = [q for q in bet["fixes"] if q in m["flipped"]]`; :222 `broke = [q for q in bet["risks"] if q in m["regressed"]]` |
| 9 | verdicts EFFECTIVE, PARTLY, MIXED, HARMFUL, NO EFFECT, each with a next step and the `git checkout` to roll back (42) | SUPPORTED, with a gap | :65-68 `NEXT_STEP`; :257 `f"  roll back: git checkout {bet['git'][:12]} -- loadout/{bet['piece']}"`. Gap: :256 prints the rollback line only for HARMFUL, NO EFFECT or MIXED, and only if `bet["git"]` is set. |
| 10 | "regressed and named by no bet" (43); points to the `~piece` arm and `--rent` (77) | SUPPORTED | :259-260 `"regressed and named by no bet, fix before the next bet: ... bench {bet['arm']}~<piece>, then benchGHM.py --rent"` |
| 11 | settle prints the rollback command and never runs it (44, 82) | SUPPORTED | :38 `"settle prints the git command; it never runs it."`; the only subprocess call is `git rev-parse` at :164 |
| 12 | staggered generations via `versions()` (50) | SUPPORTED | :89-95 groups rows by `pieces_sha`, oldest version first |
| 13 | per-task transition table in `diff` (51) | SUPPORTED | :111 `"""AHE's transition table..."""`; :113 keys `regressed, flipped, unstable, stable_fail, stable_pass` |
| 14 | noise is refused as a bet target (52) | SUPPORTED | :190 `"REFUSED: unstable under this version, noise not signal: "` |
| 15 | NO KEY is left out; NO ANSWER counts as WRONG (53) | SUPPORTED | :55 `GRADED = {"RIGHT": "RIGHT", "WRONG": "WRONG", "NO ANSWER": "WRONG"}     # NO KEY and the rest are not a grade` |
| 16 | retention rate and net = flips − regressions (54) | SUPPORTED | :119 `out["retention"] = ...`; :120 `out["net"] = len(out["flipped"]) - len(out["regressed"])` |
| 17 | diff lists REGRESSED first and stable passes as "protect" (55) | SUPPORTED | :150 `("regressed", "REGRESSED, fix these first")` comes first; :152 `("stable_pass", "held RIGHT, protect")` |
| 18 | `changes.txt` plus `show` (56); `changes.txt` is append-only (81) | SUPPORTED | `changes.txt:1` `"...appended by workshop/bench/evolveGHM.py. Never edited by hand."`; :172 `path.open("a", ...)`; :276 `def show_lines` |
| 19 | `show` prints a receipt line for an EFFECTIVE bet (57) | SUPPORTED | :284 `f"  receipt: workshop/bench/changes.txt {b['id']} EFFECTIVE (lock {b['lock']}): a blessing may cite it"` |
| 20 | settle flags `FITTED` (67) | SUPPORTED | :262 `"  FITTED, the piece names what it is to fix (an answer, not a mechanism): "` |
| 21 | cost before → after beside every verdict; `--cheaper` (78) | SUPPORTED | :253 `cost ${got['cost'][0]:.3f} -> ${got['cost'][1]:.3f}`; :254 `cheaper {'held' if ... else 'FAILED'}` |
| 22 | STALE note; a bet compares one model only (79) | SUPPORTED | :266 `"  STALE: before and after are over {STALE_DAYS} days apart..."`; :69 `STALE_DAYS = 7`; :157 `"a bet compares one model only"`; :212 settles on `bet.get("model")` only. Note: the code checks only time apart, not "other machines" as MAP.md:79 says. |
| 23 | bet `--level memory` (61) | SUPPORTED | :58 `"memory": "what is carried to the next session..."` |
| 24 | a bet at `--level setting` is allowed (69) | SUPPORTED | :60 `"setting": "settings.json, env, the model or plugins..."` |

## Other claims about GithubMaster

| Claim (MAP line) | Verdict | Source line |
|---|---|---|
| `evolveGHM.py --selftest` isn't in `config/checks.txt`, and that is Max's file (91) | SUPPORTED | `config/checks.txt:2` `"Only Max changes this file. Sessions cannot edit it."`; lines 4-14 list no evolveGHM |
| "the bench's `--selftests` already runs it" (91) | NOT CHECKED | `benchGHM.py:6` says `--selftests` runs "only every piece's own --selftest", and evolveGHM isn't a piece. I didn't read the code that collects the selftests. |
| `benchGHM --hindsight` reads transcripts (30) | SUPPORTED | `benchGHM.py:21-23` `"every tool call in this PC's transcripts (the newest N) asked again of the hooks..."` |
| `--odds` (32), `--worktree` (59), `--incidents` (87) exist | SUPPORTED | `benchGHM.py:19`, `:11`, `:9` |
| Benjamini-Hochberg in `--odds`; `--paired` sign test; `--rent` leave-one-out and its 7-day rule | NOT CHECKED | I read only `benchGHM.py:1-80`. `evolveGHM.py:36-37` repeats the `--rent` claims, but that is the same author, not independent support. |
| usage.txt has the columns `transcript`, `turns`, ... `checks` (28) | Indirect only | `evolveGHM.py:129-131,142` reads those keys. I didn't open usage.txt itself. |
| Everything else marked "here" (lines 17-18, 21, 27, 29, 31, 44, 59-61, 68-70) and the practices rule (9) | NOT CHECKED | — |
| Everything marked "open" (30, 57, 59, 71, 86-90) | No check possible | These are plans, not claims about current code. |

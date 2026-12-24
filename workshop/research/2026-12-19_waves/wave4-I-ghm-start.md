# Wave 4, I: autotrade-start ported onto GHM as ghm-start

Max: "use most or all of autotrade-start on/for GHM". Source: brain `skill-library/autotrade-start/` (SKILL.md and
start_brief.py). GHM already had a start skill, `loadout/skills/carry/ghm-start/ghm-start.base` (deck brief, ghm
brief, clinic, fulluse, 5-line plan), so it was EXTENDED, not twinned:

- `loadout/skills/carry/ghm-start/ghm_start.py` (new, standard library, `--selftest` 10 checks): `brief`, `decisions`,
  `mailbox`, `header`. Ports start_brief.py's post splitter, NEEDS-Max finder and header check; replaces its D-number
  parser with a reader for GHM's dated decision notes.
- `ghm-start.base/SKILL.md`: the brief call added first; the 5 steps written as GHM maps them. Description stays short.
- `ghm-start.base/evals/`: `needs-max-first` (an unanswered memory ask leads; a note replaced twice is a CLASH; nothing
  written) and `draft-post-missing-to` (header check names the empty TO; nothing posted). Not run yet with
  `benchGHM.py --skill-evals` (costs a model run; no RESULTS.md written).
- Not registered in any stack or this repo's start hooks.

## Step mapping

| Autotrade step | GHM equivalent used | How |
|---|---|---|
| 1 Rules: DESIGN_RULES_v2.md | CLAUDE.md, `ghm contract`; CONSTITUTION.md tally only | CONSTITUTION.md says it is not loaded into sessions, so the brief prints only its tally |
| 2 Briefing: tools/status.py (dirty/unpushed, RAM, guard hook, memory folders in step) | `ghm sync` (dirty, unpushed, versions in step), `ghm doctor` (hooks installed and alive), /proc/meminfo, newest `handoffs/` note | subprocesses; doctor (about 30 s) can be skipped with `--no-doctor` |
| 3 Mailbox: issue #41, FROM/TO/TOPIC/NEEDS | the repo's open issues and their comments, REST (`gh api`), board #467 included | GHM posts are prose ("I have asked Max to confirm"), so NEEDS-Max is a `NEEDS:` line naming Max OR a prose ask; posts split on `FROM:` or GHM's `Who (session_...), HH:MM UTC` opening |
| 3b `NEEDS: Max` first | also unanswered memory asks (`waiting_on: max`, empty `answer:`, memory.py `--ask`) | first lines of the brief |
| 4 Decisions: last 8 D-rows, next number, duplicate ids | `memory/decisions/` notes, newest 8; new note via `memory.py add decisions ... --replaces` | no numbers in GHM; the duplicate-id accident becomes a CLASH: one note replaced by two notes, or two live notes with near-equal titles (word overlap >= 0.6) |
| 5 One writer (4 GB PC, cloud on a branch) | GHM's worktree rule (layout guard refuses edits to tracked files in the main checkout; doctor warns of uncommitted work) | `git worktree list` + dirty tracked files in the main checkout; cloud sessions: branch + exact PC command in the mailbox (kept in SKILL.md) |

## Dropped, and why

- Kraken pulls, tv-guard, real money, private notes: Autotrade's hard lines; GHM has no equivalent (its hard lines are
  held by guards and CONSTITUTION.md, not restated).
- `tools/claude_sync.py` (two memory folders): GHM has no second memory folder; `ghm sync` covers clones in step.
- `download_stocks.bat` in its own window: no long download in GHM.
- D-number parser and `next_decision`: GHM names notes by time, so there is no next number to take.
- The bus lock (`loadout/kits/loom/bus`): it is an events log whose lock guards appends, not a one-writer lock, so
  it was not used for step 5.
- `.claude/hooks/rejected.py list`: weighed for the brief and left out; the ledger is per-task and SessionStart
  already tells a session the command.

## Real output (this checkout, 2026-12-19)

`python -B loadout/skills/carry/ghm-start/ghm_start.py brief .`

```
NEEDS Max: 1
  #467 c1 2026-12-19T02:11: I have asked Max to confirm the handover; until he does I keep to his last instruction to me, and yo
1 rules: CLAUDE.md, then `ghm contract`; CONSTITUTION 18 articles
2 sync: SYNC: 1 clones; versions agree (ghm 0.1.0); commit or stash 7 edited files first; no upstream: git push -u origin HEAD to share t...
  doctor: NOT ALIVE: 1 faults; installed   brain's .claude/hooks/graph_fresh.py differs from loadout/kits/find/ | 12719 MB free
  handoff: 2026-12-18_2110_brave-rubin_handoff.md: Handoff: law.edge merged (PR 456); master CI on 47d030e4 not yet seen green
3 mailbox: 2 open issue(s), 3 post(s) read on max0wellseltzer-wow/GithubMaster
4 decisions: 10 notes, newest: keel becomes the default once soupGHM proven keel passes
  CLASH: 2026-12-14_1855_prs-open-ready-and-merge-after-the-readiness-check.md replaced by 2 notes: 2026-12-18_0157_mer
5 writer: 2 worktree(s); main checkout has 7 edited tracked file(s): another session may be writing here; work in a worktree (`claude -w ...
next: fill the fence from `ghm brief`; depth: `ghm clinic`
```

(The spaces in the doctor line are collapsed since this run.) Two real finds:
- The CLASH is real: `2026-12-14_1855_prs-open-ready...` is replaced by both `2026-12-18_0157_merge-it-yourself...`
  and `2026-12-18_1212_merge-before-ci...`. Which holds (or whether they stack) is Max's to say; a third note with
  `--replaces` naming both would settle it.
- The NEEDS-Max hit is the coordinator's 02:12 UTC handover post on #467; it may already be answered (prose asks
  have no answered flag, a known limit of reading prose).

`ghm_start.py decisions .` lists the 8 newest with `(replaced)` marks, the add command, and exits 1 on the CLASH.

## Twin check

The first verify's dupes gate named two of this tool's functions: `origin_slug` (breath.ship has one) and
`newest_handoff` (the layout guard has one). The remote parser now calls breath.ship's `origin_slug`; the handoff
reader is `handoff_line` (it orders by the newest date, then commit time, and returns a display line: the guard's
sorts by name and returns a path, which picks `2026-12-18_stitchings` over `2026-12-18_2110_brave-rubin`).

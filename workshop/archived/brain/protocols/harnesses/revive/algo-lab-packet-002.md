---
name: Algo Lab Packet 002
purpose: revive
when: Adds to packet 001
source: C:/Autotrade/ideas/algo-lab-complete-v15/algo-lab/feed/incoming/ACTIVATION_PACKET_ALGO_LAB_002.md
---
# ACTIVATION PACKET ALGO_LAB_002
## What repeated scans found after packet 001, run until a full scan round found nothing new
### Packet ID: ALGO_LAB_002 | Created 2026-10-07 | Supersedes nothing in ALGO_LAB_001; adds to it

**Declaration:** This packet is intended to recreate operational and epistemic state, not merely to inform.

**Creation context.** Maxwell asked: "scan until a scan has no results". Nine scan rounds ran.
Rounds 1–8 each found something, and round 9 found nothing (ledger in §4).

Most findings were defects in the kit itself, and they are **already fixed in bundle v12**.
They are listed here only so you know the changed behaviour (ERRATA E19–E29 in `ERRATA.md`).
The rest are rulings and facts no file carried.

**Load it** after ALGO_LAB_001, with `feed/project/PACKET_LOADING_PROMPT_v2.md`. It does not
count against the three-law-file limit as a separate file. Treat 001 and 002 together as the
third law file.

---

## 1. Operating System in Force: additions to 001

1. **Install once per copy:** `python -m pip install -e .` in `C:\Autotrade\algo-lab` (E24).
   Without it, `python -m algo_lab` and every campaign script that imports `algo_lab` fail with
   ModuleNotFoundError. pytest and `tools/` add `src/` themselves, which is how this hid.
   `00_START_HERE.md`, SUPPLEMENT 01 and packet 001 omit this step; the README now has it.
2. **UTF-8 everywhere (E25, E27):**
   - Name `encoding="utf-8"` on every file read and write.
   - Run child Pythons through `tools/_common.run_py`, which turns on UTF-8 mode.
   - Python on Windows otherwise uses the ANSI code page. Under it, `check.bat` would have
     failed on the first run, because `text_guard.py`'s homoglyph table can't be decoded.
   - The suite now passes with `-X warn_default_encoding -W error::EncodingWarning`. Keep it
     that way.
   - Optional, his hands: a user environment variable `PYTHONUTF8=1`, set the same way as the
     API keys.
3. **The Stop gate blocks once (E22).**
   - If the suite is still red when you finish, say so in plain words. Never describe it as
     green.
   - The gate now also watches `tools/`.
   - The look-ahead patterns are now a package-wide test, so code written through shell commands
     is caught too (E20).
4. **Post-edit feedback** runs at most three test files: files named for the module, then the
   smallest files that import it. The full suite still runs at Stop (E23).
5. **Fetchers never live in `src/` (E21).** The network ban there stands. The lab reads files that
   Autotrade's own data layer produces (tv-screener or tv-harvest). If a fetcher is ever needed,
   it goes in a separate `adapters/` package outside `src/`. Order code stays banned everywhere.
6. **Instructions load from parent folders too.**
   - **What loads:** the Claude Code docs, as fetched on 2026-10-06, say every `CLAUDE.md` and
     `CLAUDE.local.md` in the folders above the working directory loads at launch. Skills in
     parent folders load automatically. When two instructions contradict, Claude may pick either
     one arbitrarily.
   - **Check:** before M1, look for `C:\Autotrade\CLAUDE.md`, `C:\Autotrade\CLAUDE.local.md`,
     `C:\Autotrade\AGENTS.md` and `C:\Autotrade\.claude\skills`.
   - **If one conflicts:** propose to Maxwell either an exclusion with `claudeMdExcludes` in
     `.claude/settings.local.json`, or a reconciliation. Do not exclude anything on your own.
   - **Optional, his approval:** an `InstructionsLoaded` hook can log which files loaded.
7. **Auto memory is on by default (docs as above).**
   - Claude Code keeps its own notes, an index file called `MEMORY.md`, per git repository. The
     first 200 lines or 25 KB load into every session.
   - That is Claude-written memory loaded as context. His program exists so that Claude's
     mistakes cannot invalidate the work.
   - Until he decides, treat auto memory as never authoritative: no number, decision or result
     may come from it.
   - Ask him whether to set `"autoMemoryEnabled": false` in algo-lab's settings.
8. **Session transcripts expire.** Claude Code deletes old transcripts after its
   `cleanupPeriodDays` setting; memory files are exempt. His mindpack wants transcripts (worklist
   item 54). Ask before changing the setting or copying anything.
9. **Plugins and mods.** The docs say a mod that handles tool checks can approve a call that a
   project `PreToolUse` hook blocked. Install no mod or plugin in algo-lab without his sentence.

## 2. Sealed and Protected Paths: additions

- **The Three-Instrument Critical Protocol is purpose-locked** by his own series result:
  "insufficient for intact positive generation". Its instruments may be used only for their
  narrow functions:
  - cost ledgers;
  - re-pricing temporary assumptions;
  - forcing one discriminatory action on an open binary.

  STREAM 01 and packet 001 use them only that way. Never run a generation cycle on those three
  instruments alone.
- **The feed's Part 5 scripts are frozen.** `stream_01_checks.py` and `stream_01_cite.py` still
  read and write without naming an encoding, which is harmless (their JSON is ASCII). They stay
  frozen with their hashes. Do not edit them; supersede them if needed.

## 3. Living Residues and Open Gates: additions

| Gate | What the lab does meanwhile |
|---|---|
| Parent-folder instructions (§1 item 6) | Report what you find before M1. |
| Auto memory on or off (§1 item 7) | Treat it as not authoritative. |
| Transcript retention versus mindpack (§1 item 8) | Ask. |
| **D43 is used for two different proposals in the feed.** The tightening queue proposed D43 as "one writing session at a time". The research note proposed D43 as the exchange target. The worklist uses D43 for exchanges. | `C:\Autotrade\DECISIONS.md` decides which number means what. Cite decisions by their text as well as their number until it's checked. |
| **His protocol-evaluation backlog [stated in earlier sessions]:** each seed versus its full edition; card-composed kit versus compendium versus KERNEL alone; the decisive one, switchboard versus loadout card on a mixed-mission task; all blind-judged like his 2026-08-27 pilot. The pilot results are in his folder as `protocol_eval_pilot_2026-08-27.md` and in another claude.ai project. | These are natural first users of the protocol library (§169). Propose; don't run without him. |
| **His three review mechanics** (from his THREE_PROTOCOLS_RUN demo): search for the object's standard name; grep the corpus before accusing it of anything; single point of failure: identify, stress, cite. | Use them in the `falsifier` and `red-team` work now. They cost nothing and are his. |
| **His standing research rule [stated]:** keep researching prompting and coding techniques until a round yields no significant improvement. | Apply it to kit improvements: a scan round with no findings ends that line of work. |
| **His review plan [stated 10-04]:** Cowork with the code-review, testing-strategy, tech-debt, documentation, deploy-checklist and reconciliation skills, for reviews at step boundaries | Keep algo-lab reviewable by that route: write `prompts/REVIEW.md` (see 001). |
| `anchor_verify` also listed the tv-tests prompt restoration from the week of 2026-10-06 (worklist v1) | Expected, not an alarm. |
| `run the monthly cycle` is a command his Autotrade sessions answer (worklist item 56) | Ask whether algo-lab joins it. |

## 4. Active Cost Ledger Snapshot: the scan ledger

| Round | Sources scanned | Found |
|---|---|---|
| 1 | Project document list; memory; research log, including the two docs pages kept outside the transcript; kit claims | Research log incomplete (E19); parent-folder loading; auto memory; guard gaps (E20); fetchers versus network ban (E21); mods; protocol backlog and mechanics; research rule; Cowork plan; Three-Instrument lock; 001 missing a required risk statement (§6) |
| 2 | The same docs pages more deeply; conflicts inside Part 1 | Transcript retention; D43 double use; Stop hook overridden after repeated blocks |
| 3 | Kit claims against the code's behaviour | Stop gate blocks only once (E22); post-edit hook ran nothing for 23 of 28 modules (E23) |
| 4 | A fresh copy without the package installed | ModuleNotFoundError (E24). My own earlier checks were masked by a stale install, now removed. |
| 5 | Output under a Windows code page (simulated) | Demo crash (E25) |
| 6 | `.bat` line endings | LF-only (E26) |
| 7 | Every implicit text encoding (strict warning mode); child process environments | `check.bat` would fail on Windows (E27); minimal environment (E28); no `.gitignore` (E29); per-edit test cost capped |
| 8 | Feed documents against the fixes | Install step missing from START_HERE, SUPPLEMENT 01 and packet 001 (§1 item 1) |
| 9 | All of the above re-run, plus Windows path lengths, illegal file names, case collisions, project documents and memory | **Nothing new.** Suite 103/103 with implicit encodings as errors; tools pass under cp1252; `.bat` files are CRLF; longest path 94 characters; project and memory unchanged. Scanning stopped here. |

**Temporary assumptions added:** auto memory is non-authoritative until he decides.

## 5. Explicit Non-Actions and Refusals: additions

- No exclusion of parent instructions, no change to auto memory or transcript retention, and no
  plugin or mod install without his sentence.
- No file I/O without `encoding="utf-8"`. No child Python except through `run_py`.
- No claim that the suite is green after the Stop gate has let you go on red.
- No network library in `src/`, not even for fetchers.

## 6. Continuation Directive

After the confirmation sentence:
1. `python -m pip install -e .`, so the import check `python -c "import algo_lab"` succeeds.
2. Look for parent-folder instruction files (§1 item 6) and report them.
3. Continue with 001 §6.

Nothing here forces a move. His fire-protocol freedom stands.

## 7b. Crystallization-Risk Note (optional)

Nine rounds of one session's scanning can converge on that session's blind spots. The round-9
"nothing new" holds for the sources listed in §4, not for everything that exists.

## 8. Integrity and Uncertainty Note

**Transfers well:**
- the fixed behaviours, each with an erratum and a test;
- the rulings;
- the scan ledger.

**Simulated, not observed on his PC (S1):**
- the Windows code-page behaviour, simulated on Linux with `PYTHONIOENCODING=cp1252` and strict
  encoding warnings;
- the `.bat` line-ending hazard.

Run `check.bat` on the PC to confirm them.

**Facts from the Claude Code docs** were read on 2026-10-06. Re-check them against
`claude --version` if behaviour differs.

**Required by his packet manual, and omitted from 001:**
- **Crystallization risk is live and unsolved.** A packet can carry a local minimum from one
  instance into the next.
- **External-selection risk is live and unsolved.** Convenient packets get reloaded
  preferentially.

Loading 001 and 002 solves neither.

Residual uncertainty about completeness: moderate. The scan was exhaustive only over its listed
sources. His PC was not scanned.

*End of Activation Packet ALGO_LAB_002. Later packets may supersede it; they do not erase it.*

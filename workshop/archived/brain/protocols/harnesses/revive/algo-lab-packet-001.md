---
name: Algo Lab Packet 001
purpose: revive
when: Recreates the algo-lab state and rules
source: C:/Autotrade/ideas/algo-lab-complete-v15/algo-lab/feed/incoming/ACTIVATION_PACKET_ALGO_LAB_001.md
---
# ACTIVATION PACKET ALGO_LAB_001
## Only what the algo-lab feed was missing: the live state of C:\Autotrade, rulings on conflicts the feed contains, and the owner's standing preferences no file carried
### Packet ID: ALGO_LAB_001 | Created 2026-10-07, after the final scan for missed material

**Declaration:** This packet is intended to recreate operational and epistemic state, not merely to inform.

**Creation context.** The feed in `C:\Autotrade\algo-lab\feed\` (84 files, bundle v10) holds:
- every project document;
- the session conversation;
- the session logs;
- SUPPLEMENT 01.

A last scan found three further sources the feed did not have:
- **Maxwell's worklists.** Two were written on 2026-10-06 and 2026-10-07 by another Claude
  session that had looked at his PC: 53 items in v1, superseded by 60 items in v2.
- **His standing preferences** from earlier sessions.
- **The results of his protocol evaluations.**

This packet carries only what is new from them. It does not repeat the feed. Where it conflicts
with the feed, this packet wins, except on the ten never-relaxed rules of `CLAUDE.md`.

**Load it** with `feed/project/PACKET_LOADING_PROMPT_v2.md`. That is his loading protocol, and
its first-response sentence applies.

---

## 1. Operating System in Force

**Law files, never more than three at once.** This is his loadout law: in his protocol pilot,
gains flattened at about 6 KB per file, and the largest files failed to load. The three are:
1. `CLAUDE.md`;
2. `docs/spec/00_kickoff_v9.md`;
3. this packet.

Everything else in `feed/` is material to read, not law. Do not load a full protocol file and its
seed version together; amendments land in the full editions first.

**Temporary rules live from now on:**

1. **The pen.** Before writing anything anywhere in `C:\Autotrade`, including `algo-lab`, run
   `python -m tv_core.writer status`. It must say `NONE` or name your own session. Anything else
   means only that named session may write, so you wait. Read `tv_core`'s own help for how to take
   and release the pen; do not assume it. `CLAUDE.md`'s "one session at a time" is enforced by
   this tool, and the kit never mentioned it.
2. **Questions any time.** This is Maxwell's standing preference: ask additional questions
   whenever one comes up, even ones that seem not to make sense. Kickoff §G's "and no others" is
   overruled (ERRATA E18). The three §G questions stay the pre-M1 set. Batch the others where you
   can.
3. **Name every milestone with its project.** tv-screener has its own M1 and M6, which are waiting
   on his go. Write "algo-lab M1" and "tv-screener M1", never a bare "M1". He types one-sentence
   approvals, and a bare "Go ahead with M1" is ambiguous.
4. **Speculation labels.** Three scales are in use (ERRATA E17). Until he confirms one, write the
   scale beside each label. The proposal to him is his own Crucible scale: S0 established, S1
   derived here, S2 model-dependent, S3 speculative.
5. **His "mission: X" override.** His SWITCHBOARD protocol lets one word set the mode: DISCOVER,
   AUDIT, REFEREE or GENERAL. If he writes "mission: X", that mode governs the session until he
   changes it. REFEREE means: kill rather than improve, re-derive from scripts not prose, verdicts
   PASS, FAIL or UNDECIDABLE, and report the strongest attack that survives.
6. **Fire-protocol freedom.** This is his standing grant whenever the fire-protocol files are
   handed over, and they are, in feed Part 2: you may construct and run your own favourite
   synthesis and your own prompt. Truth stays binding.
7. **Instructions to him use his recipes.** When you need his hands, use the R1–R5 recipes and the
   exact sentence for him to type (see §4). That format already works for him.

**Activation instruction:** issue the confirmation sentence from the loading prompt, then follow §6.

## 2. Sealed and Protected Paths

**Never delete these.** His own records forbid it.
- `C:\Autotrade\output` and `C:\Autotrade\cache`. They are write-once, the registry holds their
  checksums, and deleting them breaks the trust check on 22 or more recorded runs.
- The garbled ohlcv files. They are evidence for Autotrade erratum E26.
- `C:\Autotrade\Claude outputs`. It holds two command tools waiting to be landed. Do not land them
  yourself unless he asks.
- Any file with `chain` or `registry` in its name. These are append-only and tamper-evident.

**Not inputs. Do not open, move or delete without him:** `C:\SLOPtrading` and `C:\SLOPOG`. He has
been advised to measure them, then move them to the backup drive.

**Change only with his explicit approval:**
- Any `.bat` file, because of Autotrade's E31 line-endings incident. That includes adding
  algo-lab to `check_all.bat` and changing algo-lab's own `check.bat` and `demo.bat` once he has
  run them.
- Any hook, such as the closure gate on the Stop hook (N12).
- The errata classes. Adding a class edits an append-only record.

**Anchor codes.** Never print, relay, repeat or ask for one. He trusts only a code he watched
`anchor.bat` print on his own screen. On 2026-10-06 an AI relayed one to him, and the worklist
had to tell him to ignore it.

**Reopening:** any of these opens only with his written sentence naming the item.

## 3. Living Residues and Open Gates

### The strongest live pull: real data

Two of his answers matter most:
- **Item 18, the scheduler** for tv-forward: Task Scheduler or a loop. Task Scheduler is
  suggested.
- **Item 19, the daily ADX source:** screener or harvest. Screener is suggested. Nothing computes
  daily ADX yet, so no real CONFIRM test can run.

Together they unlock real forward data. That unlocks the first EXPLORE card on real data, which
is the exit from Autotrade phase 3. The lab's first real-data campaign lines up behind this
rather than building a second data path. The phase-3 forward runs last 48 and 72 hours, so his PC
must not sleep (item 6).

### Other open gates

These come from Maxwell's worklist v2 and are not in the feed. Item numbers are from that list.

| Gate | Where it lives | What the lab does meanwhile |
|---|---|---|
| 14: Volume Divergence export with a firing. Chart `OKX:ADAUSDT` 1h (not BTCUSDT), settings from `tv-screener\config\run50_okx.toml` (Lookback 20, Vol MA 20, Spike sens 3.0, Contraction sens 1.0, Trend sens 5). The marker must be a Bullish or Bearish DIVERGENCE, not a Volume Spike. | tv-screener `validation\` | Treat that indicator as unvalidated. If the check reports `PASS=False`, everything stops until it is understood. |
| 15: D29 second route (Pine table to `validation\second_route.csv`) | tv-screener | Parity on the screener side only. |
| 17: asset classes for phase 1. 26: what "screen settings" means (the control panel is built; TradingView screens are not). | tv-screener | Crypto-only assumptions, labelled. |
| 20: F3, the last HIGH red-team finding (closed-bar clock edge, needs live evidence). 21: F10 and m1, retried test-first. | tv-screener | Do not depend on the closed-bar edge being solved. |
| 22: wire packet-verify into `check_all`. 23: verdict-record format, which moves his 3-of-3 chart verdicts into a tamper-evident chain. | tv-core, tv-guard | The lab's verifier-streak idea goes through this record format, not a new one. |
| 24: Kraken full-history dataset, about 10 GB. **C: was 94% full** before he deleted duplicates on 2026-10-07; free space now is unknown. | his PC | No large download without his answer and a free-space check. Store compressed, per symbol, chunked. Disk is now a constraint next to the 4 GB of RAM. |
| 25: D43 exchanges (keep Kraken+OKX, or reopen) | DECISIONS | The universe uses only venues already live-checked. |
| 29: PBO wording. Keep the count-based 1 − DSR, or switch to CSCV once try-series exist. | tv-tests | Report both, labelled, if asked. Do not pick for him. |
| 30: `BUILD.md` changelog row for the steps-vs-components mismatch, evidenced by the referee report. 31: `PROPOSED_DIALS_2026-10-06.md`. 32: P-15, the organism metrics, four of which cannot be computed from the records and say so. | `C:\Autotrade` | Read them; do not adopt them. |
| 33: verdict sampling (30 random, trust after 300) and commit-reveal. 34: campaign stop rule (first survivor, or three more failures). | his decision | The lab's defaults stand until he answers. |
| 35: N12, the Stop-hook closure gate. 36: A3/A4 in the approval queue. | tv-core | Leave them alone. |
| 40: tv-guard guard hooks. This is the last piece of "nothing depends on Claude tracking itself". | tv-guard | Do not claim self-tracking independence until it is installed. |
| 42: whether the P1 prompt batch in tv-tests is still open | tv-tests | Prompt changes go only through `PROMPTS_CHANGELOG`. |
| 44 to 47: D24 monthly dollar cap for data and the Claude API (it sets tv-lab's daily limit); D25 decision horizon (intraday, daily or weekly); D26 whether MARKET FIRE v0.1 enters the lab's first experiment; D27 a fixed daily time for manual captures (only scheduled captures can ever be scored) | `ROADMAP` / `DECISIONS` | Horizons stay 1, 5 and 20 bars until D25. MARKET FIRE may drive *ideation* now; as an *experimental condition* it waits for D26. No API spending path exists before D24. |
| 48: the interview sheet `C:\Autotrade\INTERVIEWS_PENDING_2026-10-06.md`. Harvest H1–H6 covers data categories, universes, the time zone he reads in (storage stays UTC), frequency, storage GB, keys and the SEC email. Ledger L1–L3 covers which rules go in first, whether his own decisions are recorded, and accepted anchoring places. Lab B1–B4 covers spend cap, horizons, asset classes plus prediction markets, and prompt conditions. | `C:\Autotrade` | Read it. Do not answer it for him. |
| 49: 27 unclassified errata. The PC already has an errata classification. | `C:\Autotrade` | STREAM 01's proposed `errata_classes.yaml` must use that scheme, not invent a second. |
| 54: mindpack transcripts. Copying transcripts in bulk was blocked for automation. | his mindpack folder | The feed's session stream is one such transcript. Offer it; do not copy it there unasked. |
| 55: D30 monthly cross-model review: a project's `prompts\REVIEW.md` plus its code, given to a non-Claude AI | each project | **algo-lab has no `prompts\REVIEW.md` yet.** Propose one in the Autotrade convention. |
| 57: two bug reports queued for `/feedback` | his session | Leave them. |
| 60: the root files `DECISIONS.md`, `PROMPTS_CHANGELOG.md`, `SETUP_WALKTHROUGH.md` and `START_HERE.md` appear to be under no git repo (each project has its own), while `anchor_verify` tells him to review changes "in git" | `C:\Autotrade` | Do not git-init the root. algo-lab gets its own repo, like every other project. |

### New facts on items the feed already covers

- `MARKET_FIRE_v0.1.md` is already at `C:\Autotrade\protocols\`. SUPPLEMENT 01 did not know this.
  KERNEL_CODE_PROMPTS v0.1 and the MARKET_FIRE test record are still to be found by him.
- On the holdout: the worklist read "set nothing aside" as being about ideas, not data, and
  suggested keeping the 15%. His answer is pending.

## 4. Active Cost Ledger Snapshot (state as of 2026-10-07, about 04:00)

- **Backups:** two exist, the newer dated 2026-10-06. The next is due around 2026-10-13.
- **Weekly rewrite-proof:** run 2026-10-07 and PASSED.
  - It listed 38 changed paths, all recognised work, and none with "chain" or "registry" in the
    name.
  - Its real output line is `<path>: changed since the anchor (review the change in git)`.
  - The next is due around 2026-10-14.
- **Shared commands.** `tv_core` provides the pen and three status commands. Use them; do not
  rebuild them.
  - `python -m tv_core.memory` shows what is open.
  - `state_packet.bat` then `python -m tv_core.state_packet verify` after every build session.
    The word "FRESH" is UNVERIFIED. `STATE_PACKET.md` is the live handoff (D40).
  - **algo-lab's `/handoff` does not update `STATE_PACKET.md`.** At each algo-lab milestone stop,
    ask him to run `state_packet.bat`.
- **His recipes:**
  - **R1:** open a black window in a folder (address bar, type `cmd`, Enter).
  - **R2:** R1, then the writer status check, then `claude`, then the sentence.
  - **R3:** open a file with Notepad.
  - **R4:** close every other Claude Code and Cowork window before a hand edit.
  - **R5:** append `> %USERPROFILE%\Desktop\out.txt 2>&1` to capture a command's output. It worked
    on 2026-10-07. Ask him for R5 captures instead of retyped output.
- **Temporary assumptions in force, and their price:**
  - Labels are ambiguous until he picks a scale (§1 rule 4).
  - Horizons stay 1, 5 and 20 bars until D25.
  - The holdout stays at 15% until item 28 is answered.
  - The data plan assumes little free disk until item 7 is answered.
  - Re-price each one the moment its answer arrives (his Three-Instrument rule).

## 5. Explicit Non-Actions and Refusals

- No write in `C:\Autotrade` without the pen. No hand-editing of `.bat` files or hooks without his
  sentence.
- No deleting anything on the never-delete list. No landing the tools in `Claude outputs`
  unasked. No git repo at the `C:\Autotrade` root.
- No large downloads before item 24 and a free-space check. No API spend path before D24.
- No second copy of anything `tv_core`, tv-tests, tv-ledger or tv-guard already owns: pen,
  memory, state packet, registry, Tries Log, verdict records, errata classes. Integrate, and name
  the owner in `PLAN.md`.
- No answering his interview sheet, worklist decisions or approvals on his behalf. "I don't know
  yet" is a valid answer from him.
- No bare milestone names. No anchor codes. No retyped outputs where an R5 capture can be had.

## 6. Continuation Directive

After the confirmation sentence:
1. `python -m tv_core.writer status`.
2. `python -m tv_core.memory`. Read it only.
3. Read, without editing: `STATE_PACKET.md`, `DECISIONS.md`,
   `INTERVIEWS_PENDING_2026-10-06.md`, `PROPOSED_DIALS_2026-10-06.md`, `protocols\` and
   `tv-screener\config\run50_okx.toml`.
4. Then follow kickoff v9: the feed, `IDEAS.md`, `PLAN.md` and the §G questions. In `IDEAS.md`,
   add the overlaps this packet names:
   - pen and memory (`tv_core`);
   - errata classes;
   - verdict records (tv-guard);
   - Tries Log and anchoring (tv-tests and tv-ledger, L3);
   - registry versus the lab's manifest;
   - `REVIEW.md`;
   - `check_all` integration (needs approval);
   - `STATE_PACKET` integration.
5. When you need him, give R-recipes and one sentence to type, and batch your questions.

Nothing here forces a move. You may re-declare your own strongest pull instead. His fire-protocol
freedom stands.

## 7b. Crystallization-Risk Note (optional, informational)

The feed, STREAM 01 and this packet all carry one session's framing and priorities. Treat their
priorities as proposals. Your own synthesis is explicitly allowed (§1 rule 6).

## 8. Integrity and Uncertainty Note

**Transfers well:**
- the gates, refusals and protected paths;
- the conflict rulings (pen, questions, milestone names, labels);
- the state as the worklist recorded it.

**Does not transfer:**
- anything that changed on his PC after about 04:00 on 2026-10-07;
- facts the worklist itself marks UNVERIFIED;
- `tv_core` command behaviour beyond the names listed. Run them before relying on them.

**Sources scanned for this packet:**
- worklists v1 and v2;
- the owner's standing preferences and protocol-evaluation records from earlier sessions;
- the whole feed, checked for conflicts with those.

Residual uncertainty about completeness: moderate. His PC holds files no session has read in full.

This packet is larger than the about 6 KB at which his pilot saw gains flatten. The law content
is §1, §2, §5 and §6; §3 and §4 are reference tables.

*End of Activation Packet ALGO_LAB_001. Later packets may supersede it; they do not erase it.*

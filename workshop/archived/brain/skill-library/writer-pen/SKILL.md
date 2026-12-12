---
name: writer-pen
description: The one-writer coordination lock for a repo several Claude sessions share (tv_core.writer claim/release/status) - how to claim it, gate landings on the claim exit code, release promptly, and the hard-won rule to NEVER force-release a lock because its pid looks dead (the pid is a short-lived CLI process; liveness is not staleness) - ask the holder on issue "#41" first. Use in C:\Autotrade whenever more than one session may write, before landing anything to the shared checkout, whenever you see "the pen" / "who is writing", and the instant you are tempted to --force a lock - plus the multi-session routine - who held the pen and for how long (pen_history.py), landing into a free gap instead of camping, announcing numbers/files before writing, noticing a silently-ended peer, clean handover (when several Claude windows share C:\Autotrade, the pen has been held long, a plan names an owner you have not heard from, or before taking "the next free" number). Pairs with peer-handoff, land-a-change and decision-renumber.
---

# writer-pen

One writer at a time on a shared repo. The pen is how sessions take turns. The expensive mistake is forcing it when you think it is stale - so this skill is half protocol, half the scar that taught the rule.

## The protocol

- `python -m tv_core.writer status` - who holds it (or `Writer: NONE`).
- `python -m tv_core.writer claim "<label>"` - take it. The label is POSITIONAL, not a flag. It prints a **claim id** - keep it; release needs it.
- `python -m tv_core.writer release <claim-id>` - give it back the instant you have pushed. Do not sit on the pen.
- **Gate every landing on the claim exit code.** Capture `CLAIM_EXIT=$?` and only write if it is 0. **Never chain a claim to writes with `;`** - if the claim loses, a `;` writes anyway. Claim, check exit, then write as a separate step.

## The rule: ask before you force

- The pid printed in a claim is a **short-lived CLI process** - `writer claim` returns immediately and that pid dies. So a dead/absent pid tells you **nothing** about whether the claim is stale. **Liveness is not staleness.**
- **Never `--force`-release** a lock because the pid looks dead, or the claim looks old, or you are impatient. A live session may be mid-run behind it, writing when you clobber it.
- If a claim genuinely blocks you, **ask the holder on the cross-session channel (GitHub issue #41) and wait.** Force only on an explicit OK from the holder or from Max.

## Landing while the shared checkout is dirty

Other sessions leave the working tree dirty (hundreds of uncommitted files is normal). Do NOT stash, reset, or `git add -A` - you would clobber their work. Land by a **fresh clone of origin/main**: clone, copy your files in BY NAME, `git add <each file>`, commit, rebase-pull, push, then release the pen. (See land-a-change for the full ritual.)

## Proof / scar (this workspace, 2026-10-13)

A pen claim labeled "pc-16effb71 merge wave 3" looked stale (its pid was gone), so it was force-released (shared/writer.chain.jsonl: claimed seq 316 at 03:21Z, OVERRIDE release seq 317 at 04:37Z by max-74, re-claimed by its holder at seq 318, 04:40Z; corrected 2026-10-13 from "wave 4", which the chain does not show) - and that clobbered an ACTIVE run; the holder re-claimed 3 minutes later (writer.chain.jsonl seq 318). No #41 comment records it (checked 04:30-06:30Z). The pid was dead only because `writer claim` had exited; the session behind it was alive. "Ask before you force" exists because of that. Later the same day, two batches (`a6ca5d8`, `de60619`) landed cleanly by claiming the free pen, landing by clone, and releasing - no force, no clobber.

## The tool (ships with this skill)

```
from pen_lock import Pen
pen = Pen(".pen.json"); cid = pen.claim("land feature X")
pen.release(cid)
pen.force(ok_from="holder on #41", label="urgent")   # refused without a named OK
python pen_lock.py --selftest                        # 6/6
```
`pen_lock.py` is a portable one-writer pen for repos without `tv_core.writer`: a held pen refuses a second claim, release needs the matching claim id, and force REFUSES unless you name who approved it - staleness is never inferred from a pid. In the Autotrade repo, `python -m tv_core.writer` remains the real pen.

## Pen gaps: sharing the repo with live peers (merged from pen-gap-coordinator)

On 2026-10-12/13 five sessions shared one repo; the near-misses (pen force-released under a live holder; three sessions claiming D79-D90 at once; a plan owner silently ended with wave 4 half-built; a peer asked to write a decision it only heard secondhand) each have a home - this is the order to do them in.

1. **Look before you plan:** `python .claude/skills/writer-pen/pen_history.py --last 10` - HELD or FREE, typical hold (median 4 min over 172 holds on 2026-10-13) and free gap, any LONG hold, past forced releases. Then `ListAgents` and check the mailbox (#41).
2. **Announce before you write** (SendMessage to every live peer; #41 when it matters): files/projects you will touch, decision/erratum numbers you will take (from `origin/main`, never from a plan), the MAX_PROMPTS number. Wait for objections only as long as building takes.
3. **Build in a scratch clone while others hold the pen** (`git worktree add` from origin/main). For a busy peer, `SendMessage(..., notify_when_idle=true)` replaces polling.
4. **Land in a gap:** claim (label names the work), gate on the exit code, land by land-a-change, push, release within minutes. Heading past 30 min? Say why in the label or on #41.
5. **A long hold or a silent owner is a question, not a lock to break.** LONG = over 10x the median. Ask the holder; if not in `ListAgents` and no inbox, ask peers who owns it (peer-handoff item 7), then Max. Force only on the holder's or Max's OK.
6. **Hand over:** after releasing, tell waiting peers in one line what landed (commit), what moved (numbers), what is next free.

`pen_history.py` reads `shared/writer.chain.jsonl` read-only (never calls tv_core.writer). `--repo` defaults to `$AUTOTRADE_ROOT`, else the Autotrade folder at the home drive's root; `--now` pins the clock. `python pen_history.py --selftest` (hermetic synthetic chain); `python -m pytest -q test_pen_history.py` (6 tests: claim/release pairing incl. forced; holder/LONG/FORCED lines; free pen with a torn tail; chain left byte- and mtime-identical; missing chain). Real run 2026-10-13: FREE, typical hold 4 min, free gap 5 min, 1 forced release ("pc-16effb71 merge wave 3", max-74 at 04:37Z).

## Second scar: a --force by this skill's own author (2026-10-15 14:48Z) - and the hard stop

Decided: this was a VIOLATION, not an exception. The pen had been held under "max-a1 PC-1" since 2026-10-14;
ListAgents was empty and pid 11480 was gone, and the session (max-a1, landing D159) ran
`python -m tv_core.writer claim "max-a1 D159 ..." --force` (transcript 4443f5bc, line ~1702, 14:48:17Z). No #41
question, no OK from Max. The label being this session's own lineage and an empty ListAgents are exactly the
"looks stale" evidence the rule above says proves nothing: a cloud session or a fresh PC window does not appear in
ListAgents. Whether a live session was behind that claim was never checked; if nothing was clobbered, that was
luck, not method. A related slip the same week: a pen released without
passing its claim id (line ~4617), which the protocol above already forbids.

**Hard stop - before any command containing `writer` and `--force`:**
1. STOP. Do not run it in the same turn you decided it was stale.
2. Run `pen_history.py --last 10` and quote the holder line; post on #41 asking the holder; ask Max in one line.
3. Run the force only after an OK you can quote (holder or Max), and pass that quote in the label:
   `claim "<work> - force OK: Max 15:02Z 'take it'" --force`.
4. Report the force to Max in the same turn, with the chain seq numbers of the OVERRIDE.
There is no "it was my own claim" exception: a claim label names who claimed, not who is still behind it.

## See also: session-roster (candidate #62, added 2026-10-16)
- To name the SESSION behind a pen label and give Max its resume command: `python roster.py --pen-chain C:\Autotrade\shared\writer.chain.jsonl` (session-roster). It never releases anything.

## The force gate: a notice on #41 first, as a command (added 2026-10-16)
Three force events on 2026-10-15 in three sessions (mailbox layer of the 10-16 mining): 4443f5bc's own --force at
14:48Z (the scar above); 085faced's force-release denied by the classifier at 20:44Z ("Interfere With Workloads");
max-a1's "merge-all-branches" pen (held since 17:45Z) force-released before 20:56Z - by Max himself, the comment
says, which is the one legitimate path. No comment addressed to max-a1 about the pen existed in between. Before
step 1 of the hard stop prints anything to run, the gate must say ALLOW:
```
python pen_force_gate.py --chain <repo>/shared/writer.chain.jsonl --comments comments.json --notice <comment number> --action release --by "<you>"
HOLDER 'max-a1 merge-all-branches 2026-10-15' since 2026-10-15 17:45Z (held 184 min); last pen activity 2026-10-15 17:45Z
REFUSED notice does not name the holder ('max-a1' or 'max-a1 merge-all-branches 2026-10-15')
python pen_force_gate.py --selftest      # 11 PASS lines
```
ALLOW needs a saved #41 comment that is at least 15 minutes old (--min-age), posted after the current claim began,
names the holder (the label's first word, or the whole label) and mentions the pen or writer. Exit 0 ALLOW (it then
prints the force command with the notice URL in --by / the label, and never runs it), 1 REFUSED, 2 bad input, 3 FREE.
ALLOW is necessary, not sufficient: the hard stop's quoted OK from the holder or Max still applies.
Replay 2026-10-16 (the chain cut at the 17:45Z claim, --now 20:50Z): no notice -> REFUSED; the three comments posted
in between -> REFUSED (none names max-a1; two never mention the pen). Planted 6, caught 6.

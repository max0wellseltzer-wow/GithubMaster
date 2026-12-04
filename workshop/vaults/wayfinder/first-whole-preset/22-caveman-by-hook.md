type: experiment
status: closed 2026-11-27 (written 2026-11-25 by cloud session 012R3Cna on Max's ask; cap $40 list, set by the session: Max was not asked first)

# 22: caveman always on, by a small hook, only on questions, only for helpers, or not at all?

## Max's words (verbatim, 2026-11-25)

- "I do not think githubmasters best stacks are using /caveman skills nearly enough. Write hooks that cause far
  more optimal /caveman skill usage and then do serious and numerous experiments to find out if the cave man
  skills need to be stacked on permanently to our best usage saving stacks or if they should have hooks or other
  hard code to activate them. Or if we should have any at all. apply the best upgrades to new stacks and maps and
  presets"
- "I also think you are not using graphify and other connectors and skills nearly enough"

## What was known before (not redone)

- Ticket 20 (long build task, sonnet): caveman plugin ultracave on (t20-pc) cost about 8% more than lean-long.
- 21-e3 (replies Max reads, haiku): output cut real (-31% to -39%), cost per answered question up (+10% to +46%).
  Cause found there: the plugin's rule block (ultracave 2,368 bytes, caveman 4,923) is a fresh cache write each
  session, at 2x input price on a 1h cache, larger than the output it saves in a 1-3 turn exchange.
- Gaps 21-e3 named: sonnet; a long conversation where one write serves many replies; caveman by smaller text.

## What was built for this (loadout/kits/shrink/caveman/)

| piece | event | what it gives | bytes |
|---|---|---|---|
| `caveman.core` | SessionStart | the reply rules, about 70 tokens, once a session | about 450 |
| `caveman.gate` | UserPromptSubmit | one line, only on a prompt that asks something (a question, "explain") | about 90-180 |
| `caveman.sub` | SubagentStart | a subagent's final report written as fragments | about 230 |

`--style gloss` (default) adds "an id the reader may not know: a few plain words on first use" (the s5o incident);
`--style terse` leaves it out. No plugin needed.

## Experiments

| id | where | arms | runs |
|---|---|---|---|
| E1 | 8 of Max's real questions (reader-exam.toml + reader-exam-2.toml), sonnet, follow-ups counted | plain, ultra (plugin), core, core-terse, gate, ultra-core (plugin + core), trip | 3 a task (trip 1) |
| E1h | the same on haiku | plain, ultra, core, gate | 3 a task |
| E2 | one long conversation: the 8 questions in ONE session, one after another (does a plugin write pay over many replies?) | plain, ultra, core, gate | 3 |
| E3 | the long build task (long-cloud-exam.toml), sonnet | lean-long, +core, +gate, +sub, t20-pc | 3 |

## Pre-registered expectation (written before any counted run)

- E1: core and gate cut output 15-30% against plain, and cost per answered question falls 0-15% (their write
  is about 1/8 of the plugin's). ultra and ultra-core cost more than plain (as 21-e3). core-terse loses the
  plain-words point more often than core.
- E1h: as E1 but smaller savings (haiku's output is a smaller share).
- E2: ultra's extra write is paid once over 8 replies; it gets near plain or under it. core and gate under plain.
- E3: core and gate TIE with lean-long (a build session's replies are few); sub saves 0-5% only if subagents run;
  t20-pc costs more than lean-long (as ticket 20).
- Verdict rule (ticket 17's): a winner needs every run under every plain run, or a median beyond plain's own
  range. Anything else is a TIE, and a TIE does not go into a preset.

## Tripwires

1. `trip` must lose must-say in at least 6 of 8 tasks while plain keeps it in at least 6 of 8; else the judge is VOID.
2. In E3, `--keep` must pass on the repo with the new presets before any run (lesson from ticket 20).

## Found on the way (before results)

- **21-e3's cost per answered question was overcounted.** `claude -p --resume` reports the whole session so far
  (checked: a 2nd turn reported output 8 = 4 + 4), and reader_exam.py added those totals, so turn 1 was counted
  once more per follow-up. Fixed (each follow-up = its total minus the turns before); new rows carry
  `resume_fix`. 21-e3's verdicts lean against arms with more follow-ups; its turn-1 numbers stand.
- `caveman.later` was added after E2's first runs showed where the cost goes (below): it was not in the
  pre-registration.
- The long task's reference patch no longer applies on master after 2026-11-25 (presetGHM.py and benchGHM.py
  changed): `--keep` FAILED there. E3 runs on ticket 20's own base (b26c9f0) with the caveman pieces copied in;
  `--keep` OK there.
- The session paused on 2026-11-25 at 06:21; every run after that errored (cost 0). Those rows were removed
  and the runs made again on 2026-11-27.

## Results

### E1: one question, sonnet (8 tasks, 3 runs an arm; 168 runs; rows `reader-exam*.toml`, resume_fix)

Tripwire 1 ARMED: trip must-say 0/8, plain 24/24.

| arm | must | plain words | p1+p2 | out t1 vs plain | $ t1 vs plain | follow-ups/run | $ answered vs plain | tasks beyond plain's range (cheaper/costlier) | verdict |
|---|---|---|---|---|---|---|---|---|---|
| plain | 24/24 | 5/24 | 42/48 | 0 | 0 | 0.29 | 0 | - | - |
| core | 23/24 | 8/24 | 36/48 | -6% | 0% | 0.50 | +14% | 0/5 | COSTS |
| core-terse | 23/24 | 2/24 | 43/48 | -20% | -9% | 0.42 | +3% | 1/2 | TIE |
| gate | 24/24 | 4/24 | 43/48 | -5% | -1% | 0.42 | +5% | 1/2 | TIE |
| ultra (plugin) | 23/24 | 3/24 | 40/48 | -27% | +14% | 0.62 | +28% | 0/6 | COSTS |
| ultra-core | 22/24 | 4/24 | 40/48 | -25% | +20% | 0.67 | +36% | 0/5 | COSTS, no synergy |
| trip | 0/8 | 5/8 | 12/16 | +25% | +68% | 1.25 | +120% | 0/7 | detected |

Reading: on a one-question session nothing saves. The plugin cuts output most (-27%) and costs most (+28%):
its rules are a fresh cache write, and its terse replies draw twice plain's follow-ups (0.62 against 0.29).
The gloss line did not stop follow-ups (core 0.50).

### E2: eight questions in ONE session, sonnet (rows `chain ...`, resume_fix; no follow-ups)

| arm | runs ($) | median | vs plain | every run under every plain run | verdict |
|---|---|---|---|---|---|
| plain | 0.127-0.144 (9) | 0.137 | 0 | - | - |
| ultra (plugin, always on) | 0.112 0.112 0.104 0.125 0.125 0.126 | 0.118 | -13% | yes (max 0.126 < min 0.127) | WINS on long talks |
| ultra-core | 0.111 0.124 0.112 | 0.112 | -18% | yes | lead (3 runs), no gain over ultra beyond noise |
| later2 (later + one-line reminder) | 0.120 0.119 0.106 0.136 0.122 0.152 | 0.121 | -11% | no (2 of 6) | lead |
| core-terse | 0.113 0.130 0.115 0.133 | 0.122 | -8% | no | TIE |
| gate | 7 runs, 0.108-0.140 | 0.131 | -2% | no | TIE |
| core | 7 runs, 0.113-0.151 | 0.134 | 0 | no | TIE |
| later (v1: rules once) | 0.126 0.136 0.135 | 0.135 | -1% | no | TIE |

Where the money goes (mean output tokens per reply, replies 1-8): plain 264 673 614 2280 804 1093 980 2043;
ultra 212 380 259 2005 559 962 631 1998; later v1 325 683 331 2236 850 1012 858 2006. The plugin costs more on
reply 1 (its rules are written to the cache) and less on every reply after. later v1 shortened only reply 3,
the one its rules arrived with: rules given once inside a user turn fade, the plugin's (session start) hold.
Hence later2's reminder. Facts kept: must-say about equal in every arm (6-8 of 8 per run).

### E1h: one question, haiku (8 tasks, 3 runs an arm; resume_fix)

| arm | must | plain words | out t1 vs plain | follow-ups/run | $ answered vs plain | beyond plain (cheaper/costlier) | verdict |
|---|---|---|---|---|---|---|---|
| plain | 20/24 | 6/24 | 0 | 0.42 | 0 | - | - |
| core | 18/24 | 6/24 | -23% | 0.75 | -0% | 2/1 | TIE |
| core-terse | 21/24 | 3/24 | -27% | 0.79 | -8% | 3/0 | TIE (lead) |
| gate | 21/24 | 6/24 | -10% | 0.58 | -4% | 1/0 | TIE |
| ultra (plugin) | 18/24 | 5/24 | -27% | 0.71 | +9% | 1/2 | COSTS |

### E3: the long build task, sonnet (10 steps a run; rows in t20base's usage.txt, question long-cloud)

| arm | runs | $ a run | median | vs lean-long | out (median) | subagents | checks | verdict |
|---|---|---|---|---|---|---|---|---|
| lean-long | 4 | 0.957 0.815 0.799 0.738 | 0.807 | 0 | 23,643 | 0 | 40/40 RIGHT | - |
| +core | 3 | 0.923 0.827 0.788 | 0.827 | +2% | 23,410 | 0 | 30/30 | TIE |
| +gate | 3 | 0.760 0.759 0.733 | 0.759 | -6% | 21,487 | 0 | 30/30 | TIE (max 0.760 > lean-long min 0.738) |
| +sub | 3 | 0.781 0.746 0.716 | 0.746 | -8% | 20,997 | 0 | 30/30 | TIE: no subagent ran, so its hook never fired: -8% is noise |
| +later | 3 | 0.901 0.714 0.805 | 0.805 | 0 | 23,265 | 0 | 30/30 | TIE (round 1 was later v1) |
| t20-pc (plugin on) | 3 | 0.806 0.833 0.898 | 0.833 | +3% | 23,052 | 0 | 30/30 | TIE |

`sub` never fired yet showed -8%: on this task, about ±8% is run-to-run noise.

## Verdict (against the pre-registration)

- E1 as expected for the plugin (costs); wrong for core and gate (expected 0-15% cheaper, got TIE or +14%).
- E2 as expected: one rule write shared over 8 replies pays. Only the plugin, always on, WINS (-13%).
- E3 as expected: everything TIES on build work.
- Hooks do not beat the plugin. Caveman given by a small hook (core, gate, sub, later) never won anywhere.
  Rules said once in a user turn fade (later v1); a one-line reminder each turn (later2) leads but does not win.
- So: caveman stays as the plugin, always on, from session start, but only in a preset for long talks.
  Not in one-question work (costs) and adds nothing to build work (ties).

## What went into the loadout

- `loadout/presets/archive/use/lean-talk.json` (archived 2026-11-29): lean-long plus `plugins.on --on caveman@caveman`. lean-long is unchanged
  (needs Max's yes). On Max's PC caveman is already on at user level, so there lean-long is already this.
- `loadout/stacks/talk.txt`: the lean stack plus the plugin on.
- The four hook pieces stay in `loadout/kits/shrink/caveman/` as stackable pieces, marked TIE: no preset uses them.
- 2026-11-29: Max's yes came on the parallel ticket [22-cave](22-cave.md) ("I choose A"). lean-long, lean-short, lean-lang,
  ultra-cloud and the three syn-* presets now run `kits/shrink/cave/cave.hook --mode micro` (a terse rule by hook, plugin off).
  lean-talk keeps the plugin and not the hook.

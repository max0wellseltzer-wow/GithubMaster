# GithubMaster's caveman plugin (caveman@githubmaster)

Claude's reply style for Max: short, plain and exact, with full numbered steps whenever he must act. It replaced
the third-party `caveman@caveman` on 2026-11-29, whose prompt hook said "no unrequested walkthroughs" against
Max's own rule "tell me how to do everything step by step". Here one ruleset says which rule wins, and every hook
line agrees with it.

The marketplace that lists it is `.claude-plugin/marketplace.json` at the repository's root. No preset in use switches it on: the
`lean-talk` preset that did lost to plain lean-long and is archived (`loadout/presets/archive/use/lean-talk.json`).

## Measured

2026-11-29, chain exam (sonnet, 11 replies in one session, 6 sessions per arm, rows in
`workshop/bench/usage.txt`): median $0.200 per session against lean-long's $0.164 (+22%, every run dearer: a LOSS);
must-say 53/66 against 61/66; the three steps questions 14/18 against 18/18. lean-long alone (the Concise style,
no caveman) did best on both.

2026-12-18, a six-turn session on spark-long (sonnet, two sets of 5 sessions an arm, `/caveman:caveman` typed first;
`workshop/research/2026-12-18_caveman-vs-raw/`): median $0.144 against $0.103 (+40%) and $0.151 against $0.116
(+30%), every run dearer in both sets: a LOSS. Replies about 40% longer; facts 70/70 and code checks 25/25 in
both arms. What saved there instead: `caveman.core --style tight` (rules once at session start, no line per prompt).

## Install it (inside Claude Code)

1. Type `/plugin marketplace add max0wellseltzer-wow/GithubMaster` and press Enter.
2. Type `/plugin install caveman@githubmaster` and press Enter.
3. Restart Claude Code (or start a new session).
4. Type `/caveman:status` and press Enter. The reply says caveman is on and names the hooks that run.

If the third-party plugin is also on, switch it off so the two do not both talk: type `/plugin`, pick
`caveman@caveman`, pick Disable.

## Switches

| Type | Does |
|---|---|
| `/caveman:caveman` | on (the default once the plugin is on) |
| `/caveman:off`, "stop caveman", "normal mode" | off for this session |
| `/caveman:steps` | the next reply is a full step-by-step guide |
| `/caveman:explain` | the next reply explains in full, plain words |
| `/caveman:status` | whether caveman is on, and which hooks run |

`GHM_CAVE=off` in the environment turns it off everywhere. `GHM_STEPS=off` silences the steps line.

## Files here

| File | What it is |
|---|---|
| `.claude-plugin/plugin.json` | the plugin's name and version |
| `skills/caveman/SKILL.md` | the one ruleset, with "Who wins when two rules pull apart"; the hooks read it from here |
| `skills/off`, `skills/steps`, `skills/explain`, `skills/status` | the switches above |
| `hooks/hooks.json` | which events run `hooks/cave.py` |
| `hooks/cave.py` | the hooks: `--start` (the rules at a start, /clear, compaction; one line on resume), `--prompt` (switches, reminder, steps and explain lines), `--sub` (a helper's report is cut) |

## Test it

```bash
python3 -S -B apps/caveman-plugin/hooks/cave.py --selftest
```

```bash
claude plugin validate apps/caveman-plugin
```

The first prints `CAVE PLUGIN OK`; the second prints `Validation passed`. `workshop/bench/benchGHM.py --selftests`
runs the first with every other selftest.

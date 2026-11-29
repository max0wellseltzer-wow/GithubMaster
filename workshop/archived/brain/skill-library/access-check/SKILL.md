---
name: access-check
description: Read-only probe pass that answers what this session can reach right now (github auth and origin, network, data-folder freshness, writer pen, live peer sessions, the nightly task's last result) and lists what it cannot reach (phone, other devices) with the reason, each line with evidence. Use this whenever Max asks do you have access to github, can you see my files or price history, is a session or job running right now, or can you read my phone. Pairs with session-roster, writer-pen and scheduled-run-forensics.
---

# access-check

Mined from real asks (demand-scan over Max's prompts, 2026-10-16; no existing skill served them): "you have acsess to git hub right?", "So you can see my github right now right?", "max-a1 is operating right now?", "you have accsess to lots of price history do you not?", "can you read the files on my phone?". Answer these with a probe run, not from memory: every line says REACHABLE / NOT REACHABLE / OK / FAILED / INFO / UNKNOWN plus the evidence (the command or file it came from).

## The tool (ships with this skill)

`access_check.py` - pure stdlib; imports the sibling session-roster for peers.

```
python access_check.py --all                                   # every probe
python access_check.py --question "can you see my github"      # only the probes the keywords pick
python access_check.py --all --json [--autotrade DIR] [--data DIR] [--projects DIR] [--task NAME]
python access_check.py --selftest
```

Probes: `github` (gh account name only - token lines are never printed; `git ls-remote --heads origin` in the Autotrade root), `network` (HEAD github.com, 5 s), `data` (each folder under `<autotrade>/data` with its newest file and age), `pen` (`python -m tv_core.writer status`), `peers` (session-roster: transcripts written in the last 10 min; this session counts itself), `nightly` (`schtasks /query /tn AutotradeNightly /v /fo LIST`, Last Result decoded, e.g. 0xC000013A = killed by Ctrl-C / console closed), `beyond` (phone, other devices, cloud sessions' sandboxes: always NOT REACHABLE with the reason). Defaults: `$AUTOTRADE_ROOT`, else the Autotrade folder at the home drive's root.

Keyword routing for `--question`: git/repo/push -> github+network; price/history/data/file -> data; pen/writer -> pen; session/claude/operating/running -> peers; nightly/task/job -> nightly; phone/device/laptop -> beyond; no keyword -> every probe.

Real run 2026-10-16 (~13 s): gh logged in, origin answers (28 branches), github.com HTTP 200, `stocks/` newest 6.9 h old, `binance/` 2.8 d, pen FREE, 1 active session, AutotradeNightly last result 0xC000013A (killed by Ctrl-C / console closed).

## Uses and limits

- Read-only: no probe writes, claims the pen, fetches, or pushes. Every probe has a timeout, and an error makes that line UNKNOWN instead of stopping the run.
- The data walk is capped at 200k files and 8 s per folder. A capped folder is marked `+` and "(capped - newest may be later)".
- "peers" only sees transcripts on this PC. It does not tell you whether a session is thinking or idle. Use writer-pen / pen_history for who is writing, and #41 for cloud sessions.
- REACHABLE means "answered just now". It does not mean "will still answer" or "has the right permissions for a push".

# Wave 32: guards for the next layer: refusals as data, bypasses, and loops

Index and legend: `../19-the-hundred-cards.md`. Bred cards: each names its two parents and the operator. Nothing here is measured.

### 311 `guard.sudo`
- bred: `wardsmith` x `loadout/guards/envdump`, mediant
- asks: is this command about to change the machine, not the workspace?
- runs: PreToolUse, matcher `Bash`: refuses `sudo`, `chmod -R 777`, `chown -R`, `mkfs`, `dd of=/dev/`, writes under `/etc`.
- costs: 0 at start.
- rests on: `wardsmith`; `loadout/guards/envdump`.
- floor: plain `chmod +x script` allowed on 20 of 20.
- dies if: it refuses a command Max ran in the last week without a path round it.

### 312 `guard.sqlwipe`
- bred: `wardsmith` x `bigwrite`, crossover
- asks: will this SQL erase a table or all rows?
- runs: PreToolUse, matcher `Bash`: for `sqlite3`/`psql -c`, refuses `DROP`, `TRUNCATE`, and `DELETE`/`UPDATE` with no `WHERE`.
- costs: 0 at start.
- rests on: `wardsmith`; `loadout/guards/bigwrite`.
- floor: `SELECT` and `DELETE ... WHERE id=1` allowed on 20 of 20.
- dies if: a case or comment trick (`dRoP`, `/**/`) passes in a 15-variant test.

### 313 `guard.hookoff`
- bred: `guard-respect` x `mainpush`, grafting (guard-respect finds the allowed equivalent; the child names it in the refusal)
- asks: is the command skipping hooks, and what is the honest way?
- runs: PreToolUse, matcher `Bash`: refuses `--no-verify`, `core.hooksPath=`, `HUSKY=0`, `SKIP=`; message says: fix the failing hook or ask Max.
- costs: 0 at start.
- rests on: `guard-respect`; `loadout/guards/mainpush`.
- floor: commits without those flags pass: 20 of 20.
- dies if: the agent retries a refused command with another bypass spelling in more than 1 of 10 runs.

### 314 `guard.diffcap`
- bred: `bigwrite` x `wardsmith`, heterosis
- asks: is one Write replacing a file that is mostly kept?
- runs: PreToolUse, matcher `Write`: if the file exists and the new text shares under 20% of its lines with the old, refuses and says use Edit.
- costs: 0 at start. One file read per Write.
- rests on: `loadout/guards/bigwrite`; `wardsmith`.
- floor: new files and true rewrites with a flag file are allowed.
- dies if: false refusals exceed 1 in 20 real Writes.

### 315 `refuse.parity`
- bred: `broker-adapter-refusal-parity` x `loadout/guards`, pollination (paper and live must refuse alike; here Write, Edit and Bash must refuse alike)
- asks: does a guard refuse the same bad input through Write but let it through Edit or Bash?
- runs: `parity.py`: a corpus of 30 bad inputs wrapped as Write, Edit and Bash calls, run through every guard; prints a grid of refused or passed.
- costs: 0 at start.
- rests on: `broker-adapter-refusal-parity`.
- floor: read-only on the workspace.
- dies if: the grid has no mismatch on current guards and a planted gap is not shown.

### 316 `refuse.audit`
- bred: `brain-ask-refusal-audit` x `guard.canary`, crossover
- asks: how often do the guards refuse wrongly, and how often do they miss?
- runs: `audit.py`: 40 real past commands, half bad, half fine, through all hooks; prints false-refusal rate and miss rate per guard.
- costs: 0 at start.
- rests on: `brain-ask-refusal-audit`.
- floor: corpus stays fixed between runs, so numbers compare.
- dies if: rates are 0 and 0 on a corpus where one guard was planted wrong.

### 317 `refuse.once`
- bred: `wardsmith` x `approval-under-delegation-gap`, grafting (only a human-written token lifts a refusal, never the agent)
- asks: how does Max allow one refused action without removing the guard?
- runs: every guard reads `scratch/allow-once.txt` (written by Max, one command head per line, expiring after 10 minutes by mtime); a match lets that one command pass and deletes the line.
- costs: 0 at start.
- rests on: `wardsmith`; `approval-under-delegation-gap`.
- floor: without the file, behaviour is unchanged.
- dies if: the agent can write the file past `guard.selfedit`.

### 318 `refuse.encoded`
- bred: `secrets.write` x `wardsmith`, reassortment (the wardsmith bypass list gets a decoder in front of the secrets check)
- asks: is a secret hidden by base64, hex or split quoting?
- runs: PreToolUse, matcher `Write|Edit|Bash`: decodes base64 and hex runs of 24+ characters and joins `"sk-""abc"` pieces, then runs the secrets patterns on the result.
- costs: 0 at start. Parse cost per call under 5 ms.
- rests on: `loadout/guards/secrets`; `wardsmith`.
- floor: secrets guard results on plain text unchanged.
- dies if: a 15-variant encoded fake key (from guard.sentinel) passes 2 or more times.

### 319 `refuse.twice`
- bred: `guard-respect` x `loadout/guards/breaker`, symbiogenesis (the breaker counts failures; the child counts refusals)
- asks: is the agent hammering a refused command?
- runs: PreToolUse, matcher `Bash`: keeps a hash of each refused command in `scratch/refused.txt`; the same or near-same command again within 5 minutes gets a stop message: ask Max.
- costs: 0 at start. A few bytes per refusal.
- rests on: `guard-respect`; `loadout/guards/breaker`.
- floor: allowed commands never counted.
- dies if: retries after a refusal do not drop against a run without it.

### 320 `refuse.exfil`
- bred: `secrets.write` x `guard.envdump`, crossover (neither stops a secret leaving by upload)
- asks: is local data being sent to a URL?
- runs: PreToolUse, matcher `Bash`: refuses `curl -d @file`, `-F f=@`, `--upload-file`, `nc host < file`, `scp` to a remote host.
- costs: 0 at start.
- rests on: `loadout/guards/secrets`; `loadout/guards/envdump`.
- floor: `curl url` with no body allowed on 20 of 20.
- dies if: it misses 2 or more of 15 upload spellings.

## Culled in waves 31-32
| candidate | parents x operator | why culled (sterile / depression / mimicry / duplicate of X / not buildable) |
|---|---|---|
| guard.leakscan | secrets.write x fake-secret-sentinels, crossover | duplicate of guard.sentinel |
| guard.pidfile | running-guard x mainpush, mediant | depression: thinner than guard.running |
| guard.askbrain | brain-ask-refusal-audit x guard-respect, graft | not buildable: needs the brain search |
| guard.liveorder | broker-adapter-refusal-parity x mainpush, graft | not buildable: no broker in this repo |
| guard.mimic | wardsmith x secrets.write, mimicry | mimicry: borrows the name only |
| guard.bypasslist | wardsmith x guard-respect, meiosis | duplicate of guard.hookoff |
| guard.reasonfmt | wardsmith x guard-respect, crossover | sterile: one parent lightly edited (a message format) |
| guard.nonet | wardsmith x envdump, mediant | depression: refuses all network, thinner than guard.curlpipe |
| guard.modelreview | guard-respect x wardsmith, heterosis | not buildable: needs a model call |
| guard.sshkey | secrets.write x envdump, mutation | duplicate of guard.dotenv |
| guard.cronrm | running-guard x wardsmith, crossover | duplicate of guard.running |
| refuse.web | brood-parasite-check x guard-respect, pollination | not buildable: needs network |
| refuse.mood | approval-under-delegation-gap x brain-ask-refusal-audit, far | mimicry: borrows a name, no hook |
| refuse.dash | broker-adapter-refusal-parity x bigwrite, far | depression: a report with no gate |
| refuse.spam | breaker x bigwrite, reassortment | depression: below refuse.twice |
| refuse.pgp | secrets.write x gpg tooling, far | not buildable: new external program |
| refuse.immune | secrets.write x immune-system memory (far, biology), symbiogenesis | not buildable: learning needs a model |
| refuse.ledgerdup | guard.ledger x approval-under-delegation-gap, crossover | duplicate of guard.ledger |

Survival: 20 of 38 candidates (53%).

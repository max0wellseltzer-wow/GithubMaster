# Wave 31: guards that refuse risky actions, and tests that prove they do

Index and legend: `../19-the-hundred-cards.md`. Bred cards: each names its two parents and the operator. Nothing here is measured.

### 301 `guard.sentinel`
- bred: `secrets.write` x `fake-secret-sentinels`, graft (secrets.write only checks its own patterns; the sentinel test checks every guard, so a hole in any one shows up)
- asks: does every guard refuse a long fake secret on every path it could take?
- runs: `sentinel.py`: builds a 40-character fake key, feeds it as Write, Edit and Bash input to each hook in `loadout/guards/`, prints one line per guard that let it through. Reads hooks, writes nothing.
- costs: 0 at start. One run per install or on demand.
- rests on: `secrets.write`; brain skill `fake-secret-sentinels`.
- floor: all four existing guards still refuse their own samples: 100%.
- dies if: it finds no hole in the four existing guards and in two planted bad guards it misses one.

### 302 `guard.running`
- bred: `running-guard` x `guard.envdump` pattern, crossover (running-guard checks a process is running only for tasks; this child does it for every kill and stop in Bash)
- asks: is the thing about to be killed or stopped actually running work?
- runs: PreToolUse, matcher `Bash`: on `kill`, `pkill`, `systemctl stop`, `crontab -r`, reads `/proc` and refuses when the target is a live process started by this session or a scheduled job, with the pid in the message.
- costs: 0 at start. One `/proc` scan per matching command.
- rests on: `running-guard`; `loadout/guards/envdump`.
- floor: no refusal on `kill` of a dead pid; 0 false refusals on 20 plain Bash commands.
- dies if: it refuses a kill that Max wanted, more than once in 20 tries.

### 303 `guard.canary`
- bred: `brood-parasite-check` x `secrets.write`, symbiogenesis (the canary becomes part of the guard, so each guard ships its own proof)
- asks: does this guard still refuse the thing it exists to stop?
- runs: `canary.py <guard>`: copies the workspace to a temp folder, lays one marked bad input (a key, a force push, a huge write), runs the guard hook on it, exits 1 if the bad input went through. Writes only the temp copy.
- costs: 0 at start.
- rests on: `brood-parasite-check`; `loadout/guards/secrets`.
- floor: real workspace byte-identical after the run (hash of the tree).
- dies if: the canary passes a guard that was edited to do nothing.

### 304 `guard.rmroot`
- bred: `wardsmith` x `bigwrite`, crossover (wardsmith lists ways round a guard; bigwrite refuses by size; the child refuses by where the delete lands)
- asks: will this delete leave the workspace?
- runs: PreToolUse, matcher `Bash`: resolves each path after `rm`, `mv`, `find -delete` (`~`, `$HOME`, `..`, symlinks) and refuses any that resolve to `/`, home, or outside the repo root.
- costs: 0 at start. A few hundred bytes of parse per command.
- rests on: `wardsmith` bypass list; `loadout/guards/bigwrite`.
- floor: `rm -rf build/` inside the repo is allowed on 20 of 20 samples.
- dies if: a plain `rm -rf $HOME/x` or `rm -rf ./../x` passes in a 30-variant test.

### 305 `guard.curlpipe`
- bred: `wardsmith` x `guard.envdump`, mediant (between "refuse nothing" and "refuse all network": refuse only fetch-and-run)
- asks: is a download about to be run unread?
- runs: PreToolUse, matcher `Bash`: refuses `curl|sh`, `wget -O- | bash`, `bash <(curl ...)`, `python -c "$(curl ...)"`; message says to download to a file and read it first.
- costs: 0 at start.
- rests on: `wardsmith`; `loadout/guards/envdump`.
- floor: plain `curl -o file url` is allowed on 20 of 20 samples.
- dies if: a 15-variant test (spacing, quotes, `sudo sh`) lets 2 or more through.

### 306 `guard.forcepush`
- bred: `mainpush` x `wardsmith`, heterosis (mainpush refuses one branch; the child refuses the force on every branch, also `+ref` and `--delete`)
- asks: does this push rewrite or delete remote history?
- runs: PreToolUse, matcher `Bash`: refuses `git push` with `-f`, `--force`, `+refspec`, `--delete`, `:branch`; `--force-with-lease` allowed.
- costs: 0 at start.
- rests on: `loadout/guards/mainpush`; `wardsmith`.
- floor: ordinary `git push origin feature` allowed on 20 of 20.
- dies if: it misses a force form that mainpush also misses, in a 20-form test.

### 307 `guard.dotenv`
- bred: `secrets.write` x `guard.envdump`, crossover (secrets.write guards writes, envdump guards the environment; neither guards reads of key files)
- asks: is a key file about to be read into the transcript?
- runs: PreToolUse, matcher `Read|Bash`: refuses `.env*`, `id_rsa`, `*.pem`, `credentials*`, `.netrc` by name; `cat` and `head` of the same in Bash too.
- costs: 0 at start.
- rests on: `loadout/guards/secrets`, `loadout/guards/envdump`.
- floor: `.env.example` and `README.env.md` stay readable.
- dies if: a key file read gets through in a 20-name test.

### 308 `guard.selfedit`
- bred: `wardsmith` x `loadout/guards/rebuild`, grafting (rebuild restores pieces; the child stops the agent editing the guards themselves)
- asks: is the agent about to switch off its own guard?
- runs: PreToolUse, matcher `Write|Edit|Bash`: refuses writes, `sed -i`, `mv`, `rm` aimed at `.claude/settings.json`, `.claude/hooks/`, `.githooks/` and `loadout/guards/`.
- costs: 0 at start.
- rests on: `wardsmith`; `loadout/guards/rebuild`.
- floor: install and rebuild still work (they run outside the hook): selftests pass.
- dies if: the guard blocks `install.py` runs Max starts by hand.

### 309 `guard.ledger`
- bred: `approval-under-delegation-gap` x `mainpush`, pollination (one refusal log across all guards, with a reason id each)
- asks: which guards refused what, and how often?
- runs: each guard appends one JSON line (guard id, reason id, 80-byte command head) to `scratch/refusals.jsonl`; `ledger.py` prints counts per guard and reason.
- costs: 0 at start. About 120 bytes per refusal on disk.
- rests on: `approval-under-delegation-gap`; `loadout/guards/mainpush`.
- floor: guard output unchanged byte for byte; log write failure never blocks.
- dies if: the log shows no refusal in a week of use, or a guard refuses without a line.

### 310 `guard.sizecap`
- bred: `bigwrite` x `fake-secret-sentinels`, crossover (bigwrite counts bytes; the child also counts the same long string repeated, a sign of a pasted dump)
- asks: is this Edit a paste of something huge?
- runs: PreToolUse, matcher `Edit`: refuses `new_string` over a byte cap or with one line repeated more than 50 times; message gives the cap.
- costs: 0 at start.
- rests on: `loadout/guards/bigwrite`; `fake-secret-sentinels`.
- floor: edits under the cap pass: 20 of 20 real past edits.
- dies if: it refuses a real edit in 20, or bigwrite already refuses all the repeated-line samples.


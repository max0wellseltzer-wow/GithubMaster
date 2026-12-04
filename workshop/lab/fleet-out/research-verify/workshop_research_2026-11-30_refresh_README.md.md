The note names one source for all of its numbers: "Everything below was run in this session; numbers are copied from the command output" (README.md:3). That output isn't saved in the repo, and I can't run commands. So every measured result below is **NOT CHECKED**. The only claims I could test are the ones about what the repo's files say, which I checked against `install/install.sh` and `README.md`.

## Section 1: the installer

| # | Claim (note line) | Source named | Verdict | Evidence |
|---|---|---|---|---|
| 1 | The README's install line is `curl -fsSL .../install/install.sh \| sh` (README.md:7) | the README | **SUPPORTED** | README.md:12: "`curl -fsSL https://raw.githubusercontent.com/max0wellseltzer-wow/GithubMaster/master/install/install.sh \| sh`" |
| 2 | The install passed, exit 0, and `ghm` landed at `$TESTHOME/.local/bin/ghm` (:11) | session output | NOT CHECKED | The install path matches the script, though: install.sh:22 `BIN="${HOME}/.local/bin"` |
| 3 | Setup said "kept at /home/user/GithubMaster" because the container sets `GHM_HOME` (:11) | session output | NOT CHECKED | — |
| 4 | With the env vars unset: "GithubMaster 0.1.0 is kept at $HOME/.githubmaster/home" (:12) | session output | NOT CHECKED | The folder matches the script's header: install.sh:12 "ghm setup      GithubMaster kept in ~/.githubmaster/home". The output text and version were not checked. |
| 5 | `ghm doctor <empty folder>` exits 1 with "has no .claude folder…" / "NOT ALIVE: 1 faults" (:13) | session output | NOT CHECKED | I did not search the doctor code for this message |
| 6 | `ghm uninstall <empty folder>` exits 0 with "GithubMaster recorded nothing here…" (:14) | session output | NOT CHECKED | I did not search the uninstall code for this message |
| 7 | The script tells the user "Open a NEW terminal, then: ghm init" (:15) | install.sh / README | **SUPPORTED** | install.sh:73 "GithubMaster is installed.\033[0m Open a NEW terminal, then:\n'"; install.sh:74 "ghm init"; README.md:17 "Then open a new terminal and run `ghm init`" |
| 8 | Before the fix, a new login shell said `ghm: command not found` (:15) | session output | NOT CHECKED | — |
| 9 | install.sh puts `~/.local/bin` first on its own PATH (:17) | install.sh | **SUPPORTED** | install.sh:30 `case ":${PATH}:" in *":${BIN}:"*) ;; *) PATH="${BIN}:${PATH}"; export PATH ;; esac` |
| 10 | Because of that, `uv tool update-shell` said "already in PATH" and wrote no profile (:17-18) | session output | NOT CHECKED | — |
| 11 | The fix runs update-shell with the PATH the script started with (:18-19) | install.sh (implied) | **SUPPORTED** | install.sh:29 `CALLER_PATH="${PATH}"   # the PATH a new terminal starts with: update-shell must look at this one, not ours`; install.sh:63 `PATH="${CALLER_PATH}" "$UV" tool update-shell >/dev/null 2>&1 \|\| true` |
| 12 | After the fix, `.bashrc` and `.bash_profile` are written and `bash -l -c 'command -v ghm'` finds it (:19-20) | session output | NOT CHECKED | — |
| 13 | Master is at da087310 (:3) | none | NOT CHECKED | I can't run git |

## Section 2: bench refresh

| # | Claim (note line) | Source named | Verdict |
|---|---|---|---|
| 14 | x-apex, headroom-exam, haiku: run 12:27, RIGHT, $0.08, P(best) 100%→82%, still leads (OPEN) (:26) | session output | NOT CHECKED |
| 15 | x-apex, long-cloud-exam, sonnet: run 12:36, WRONG (9/10), $0.57, P(best) 97%→1%; lean-long now leads at 80% and is marked REMEASURE (:27) | session output | NOT CHECKED |
| 16 | x-apex, headroom-exam, sonnet: run 12:41, RIGHT, $0.39, P(best) 97%→96%, SETTLED (:28) | session output | NOT CHECKED |
| 17 | Total spent: $1.04 (:30) | session output | **SUPPORTED** only as sums: 0.08 + 0.57 + 0.39 = 1.04. The three costs themselves are NOT CHECKED. |
| 18 | x-e7 was a scratch copy on branch `x-e7`, merged in 262bc2b, with tip 6843baae before the results commit (:33-34) | none | NOT CHECKED (needs git) |
| 19 | The bench rows record no commit for the exam repo (:34-35) | the bench rows (implied) | NOT CHECKED |
| 20 | lean-long on long-exam-5m.toml ran on Max's Autotrade repo, which is not in this container (:37) | none | NOT CHECKED |
| 21 | lean-long costs $0.849 a run and was measured before its pieces last changed (:41-42) | none (presumably `nextGHM.py` output) | NOT CHECKED |
| 22 | x-e7 rows 4-5 would cost about $0.05 together (:43) | none | NOT CHECKED |

The note doesn't cite `workshop/bench/usage.txt`, but it's the bench log (README.md:116 says `nextGHM.py` reads usage.txt). I looked for the 2026-11-30 rows there and didn't find them. The file has 7522 lines and isn't in time order. The parts I sampled were all dated 2026-11-22 to 2026-11-29: lines 0–4, 5000–5004, 5400–5402, 5800–5801, 6400–6401 and 7514–7521. The last line, :7521, is dated "2026-11-28T03:37:51". Most of the file is still unread, so whether those rows exist is NOT CHECKED. It doesn't show they are missing.

## Summary
- **SUPPORTED (5):** #1, #7, #9 and #11, all things the repo's files say. #17 holds only as arithmetic on the note's own figures.
- **NOT CHECKED (17):** everything else. These are measured results or git facts, and their only source is session output that isn't in the repo.
- **NOT SUPPORTED:** none found.

To check the bench rows, someone needs to search `workshop/bench/usage.txt` for `"t": "2026-11-30T12:` and run `git log` for da087310, 262bc2b and 6843baae.

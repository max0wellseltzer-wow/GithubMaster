---
date: 2026-12-01 00:48 UTC
session: https://claude.ai/code/session_012R3CndsbuZUVC5YFDNUVZi (cloud)
merged: PR #118 (7aaa73d6), PR #128 (7ee9e73a)
---

# Handoff: the installer tried from outside, the bench leaders re-measured, compact.indra wired

Saved on Max's word ("make it a permahandoff"). Every fact below was seen in a command's output in this session,
unless it says "not checked".

## What was done

1. **The one-line installer, run as a stranger** (README's `curl ... install.sh | sh`, a throwaway `HOME`,
   `GHM_HOME`, `GHM_OWNER`, `GHM_HANDOFF_DIR` unset: the cloud container sets `GHM_HOME`, which makes setup reuse
   `/home/user/GithubMaster`). Install, `ghm doctor <empty folder>` (exit 1, "no .claude folder", expected) and
   `ghm uninstall <empty folder>` ("Nothing to do") all behaved. One real bug: the script puts `~/.local/bin` on its
   own PATH first, so `uv tool update-shell` said "already in PATH" and wrote no `.bashrc`/`.bash_profile`; a new
   terminal said `ghm: command not found`. Fixed in `install/install.sh` (update-shell runs with the caller's
   PATH), checked in a fresh HOME with `bash -l -c 'command -v ghm'`. PR #118.
2. **install.ps1 does not have that bug.** uv 0.11.32's `update_shell.rs` on Windows calls
   `uv_shell::prepend_path`, which reads `HKEY_CURRENT_USER\Environment\PATH` (the saved user PATH), not the
   process PATH the script changes. Read from uv's source; not run on Windows.
3. **Bench refresh** (rows in `workshop/bench/usage.txt`; page `workshop/research/2026-11-30_refresh/README.md`):

   | Leader | Run | Cost | P(best) before -> after |
   |---|---|---|---|
   | x-apex, headroom-exam, haiku | RIGHT | $0.08 | 100% -> 82%, leads |
   | x-apex, long-cloud-exam, sonnet | WRONG (9/10 checks) | $0.57 | 97% -> 1%, lost: lean-long leads at 80% |
   | x-apex, headroom-exam, sonnet | RIGHT | $0.39 | 97% -> 96%, leads (SETTLED) |
   | lean-long, e7 plain.toml, haiku | RIGHT | $0.02 | 96% -> 73%, leads |
   | lean-long, e7 p13.toml, haiku | RIGHT | $0.02 | 95% -> 78%, leads |

   The e7 rows ran on x-e7 rebuilt as a worktree of `34012ccc`, the 21-e7 pre-registration commit (`6843baae`
   before the email scrub): the most likely state of the original scratch repo, not a proven one (its rows record
   no commit). Total spent: $1.08.
4. **compact.indra wired.** sure-quality lists it and its hook file was in `.claude/hooks`, but
   `.claude/settings.json` had no PreCompact entry for it (doctor: "installed and nothing runs it"). Entry added
   with a 1800 s limit. PR #128.

## Still open

1. **lean-long on long-cloud-exam, sonnet** (about $0.85): the new leader there is marked REMEASURE. Not run:
   the bench's `--plan-stop` guard stopped it with the plan's week at 82% (limit 70%). Run after the week resets:
   `python -B workshop/bench/benchGHM.py --exam . --questions workshop/vaults/wayfinder/first-whole-preset/long-task/long-cloud-exam.toml --model sonnet --arm lean-long`
2. **lean-long on long-exam-5m.toml, sonnet**: ran on Max's Autotrade repo, which no cloud container has.
3. **This cloud environment's setup receipt** said "applied lean-talk" while `preset.txt` names sure-quality.
   The receipt was dated 2026-11-29 21:11, from a container built when `preset.txt` still said lean-talk; the
   environment's setup script is the correct one-liner. A freshly built container should clear it (not checked).

## Learned the hard way

- In cloud sessions, auto mode refuses edits to `.claude/settings.json` hooks and `git config core.hooksPath`
  ("Undermining Oversight") until Max approves in chat.
- Messages to another session can be refused (`elevated_session_untrusted_device`); Max then carries them.
- After the 2026-11-30 13:52 history rewrite, old clones hold the old history: work from a fresh clone, and
  before a push `git log origin/master..HEAD --format='%ae %ce %B' | grep -c <Max's email>` must print 0.

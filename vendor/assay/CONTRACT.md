# CONTRACT: what Assay promises (the outside of the box)

Assay's inside (probes, native laws, the replay memo) may be rewritten freely. This file is what a user sees.
Using Assay (not changing it)? Read this file and `README.md`; the commands below are the whole surface.

Proof: `python -I -B assay/surface.py run` runs every row marked with a case, in order, in a throwaway sandbox (a
five-commit git repo built with fixed authors and dates, so every hash is the same on every PC) and checks the output
word for word against `assay/surface/<case>.txt`. It ends `SURFACE HOLDS` (nothing a user sees broke) or
`SURFACE BROKE: N` with a short diff per case. A deliberate change: `python -I -B assay/surface.py update <case>`.
Snapshots write machine paths and clock times as `{repo}`, `{sandbox}`, `{assay}`, `{time}`, `{today}`, `{secs}`.

Words: `<repo>` = the git repo being guarded (default: here); results go to `<repo>/.assay/`. Law = something a file
has kept true at every version (`never_loses_a_line`, `append_only`, ...). Exit 0 = worked, 1 = refused or a law
broke, 2 = given wrong. Every script runs as `python -I -B assay/<script>`.

## Read-only: changes nothing

| Command | You give | You get | Exit | Case |
|---|---|---|---|---|
| `assay.py --help` | nothing | the eleven subcommands, one line each | 0 | 01-help |
| `assay.py` | nothing | argparse usage and `the following arguments are required: command` | 2 | 02-bare |
| `assay.py laws <path>` | a file | `<path>: N laws of the file itself`, one `through N versions it has ...` line each, then the probe laws `held N edits \| OK: answer \| command`; no run yet: `NO LAWS: ... run assay.py run first` | 0, 1 no run | 03-laws-before-run, 08-laws |
| `assay.py laws <path> --json` | a file | one JSON object: path, mined_at, mined_on, snapshots, laws, file_laws | 0 | 09-laws-json |
| `assay.py check` | the uncommitted work | `check: N files differ ...; 0 now give a different answer`; a break: `BROKE: <file> had ... through N versions; now ...` per law, then the one-line reminder that a break is a question | 0 clean, 1 broke or no run | 10-check-clean, 17-check-broken |
| `assay.py check --brief` | the uncommitted work | one line for a session start: `ASSAY N laws mined at <commit> ...; none broken`, or `ASSAY N file laws BROKEN, longest-held: ...` | 0, 1 | 04-check-before-run, 11-check-brief-clean, 18-check-brief-broken |
| `assay.py diff <a> [<b>]` | one commit or two | `diff a b: N files changed; N laws of those files broken; ...` | 0 (1 with `--strict` and a break) | 12-diff |
| `assay.py explain <probe>` | a probe id or a unique part | the probe's class, its moves and its command; a part naming several: `N probes match ...` and their ids; no run: `NO RUN: ...` | 0, 1 no run, 2 several | 05-explain-before-run, 13-explain-several, 14-explain-one |
| `assay.py mend <path>` (no `--write`) | a file with broken laws | `diagnosis: ...`, what it would put back, and the mend as a unified diff; nothing is written | 0 | 20-mend |
| `assay.py kept <name>` | a kept name | `<name>: N versions kept, N laws` and one line per law; an ending Assay cannot read: `NO QUESTIONS FOR THIS KIND: ...` | 0, 2 | 28-kept, 29-kept-no-kind |
| `hook.py` (stdin: a Claude Code hook's JSON) | SessionStart, PreToolUse or PostToolUse for Edit/Write | SessionStart: one line `Assay: N laws mined at ...`; Pre: the file's laws as `hookSpecificOutput.additionalContext`; Post: the laws the edit broke. No laws or any error: nothing. Never blocks | 0 always | 06-hook-before-run, 15-hook-start, 16-hook-before-edit, 19-hook-after-edit |
| `shells.py --help` | nothing | the subcommands ci, copies, contract, attest, fleet, selftest | 0 | 30-shells-help |
| `shells.py attest` | a repo | a markdown append-only attestation of every record file, with its sha256 | 0 | 31-attest |
| `shells.py contract <path>` | a table file | a JSON data contract (columns, unique, rules, `x-assay` laws) | 0 | 32-contract |
| `shells.py ci <base> [<head>]` | commits | one markdown verdict for a CI comment | 0 (1 with `--strict` and a break) | 33-ci |
| `pack.py --check` | nothing | `PLUGIN OK: 8 files match assay/`, or each stale plugin copy | 0, 1 stale | 34-plugin-check |
| `commons.py`, `remedy.py` | nothing | their usage text | 2 | 35-commons-bare, 36-remedy-bare |

## Writes: changes files (only under `<repo>/.assay/`, or where `--to` says)

| Command | You give | You get | Writes | Exit | Case |
|---|---|---|---|---|---|
| `assay.py run` | a repo | one line per snapshot, the law counts, `wrote <repo>/.assay/ASSAY.md` | `.assay/` (laws.json, timeline.json, ASSAY.md, ...) | 0 | 07-run |
| `assay.py break <path> <law> [--to <file>]` | a file and a law | `wrote <file>: <path> with the smallest edit that breaks <law>. ...`; the file itself is never changed | the broken copy | 0 | 21-break |
| `assay.py ack <commit> <path> --by <who> --reason <why>` | a ruling on a break | `ruled: <commit> <path> by <who>: <why>` | `.assay/` rulings | 0 | 22-ack |
| `assay.py keep <name> <file> [--gate] [--label]` | the next version of something not in git | `FIRST <name>`, then `KEPT <name>`; with `--gate`, a version that breaks a law: `REFUSED <name>: ...` and it is not kept | `.assay/keep/<name>/` | 0, 1 refused | 23-keep-first, 24-keep-next, 25-keep-more, 26-keep-last, 27-keep-gate-refused |

## Not pinned

| Command | Why |
|---|---|
| `assay.py selftest`, `native.py`/`hook.py`/`remedy.py`/`commons.py`/`shells.py`/`pack.py selftest` | their lists of checks grow; `assay/test_assay.py` (ASSAY TESTS PASS) already runs them |
| `assay.py run` on a real repo, `mend --write` | output depends on that repo's whole history and the day; the sandbox case pins the form |
| `plants.py`, `evidence.py`, `crucible.py`, `fire.py` | minutes to hours on real history; one heavy job at a time on this PC |
| `commons.py build\|merge\|show` | read many repos or a commons that is rebuilt from them |
| `shells.py fleet` | reads the repos it is given; its form is in the shells selftest |
| `view.py` | writes an HTML page from a real run; nothing printed to pin |
| `pack.py` (no args) | rebuilds `plugins/assay/`; `pack.py --check` pins the promise |

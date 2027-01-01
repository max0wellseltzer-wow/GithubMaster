---
name: hook-preflight
description: Checks and runs a Claude Code hook before it goes live on Windows. Use when you add, edit or review a PreToolUse or PostToolUse hook, a guard blocks nothing or everything, or Max asks for "a guard" or "a hook".
---
# hook-preflight

## The problem (2026-10-15)
GT35 (the no-test-weakening guard) was written on Linux as
`python3 ".../no_test_weakening.py"` with matcher `Write,Edit,MultiEdit` and `onFailure: block`. On this PC
`python3` does not exist (Git Bash: `python3: command not found`, rc 127), so with `onFailure: block` it would have
blocked every edit; and the comma matcher is a regex that names no tool, so the guard would also never have run where
it was meant to. Both were caught by reading, then the hook was checked by hand: "a harmless edit passes (exit 0), and
removing a test is blocked (exit 2)" (transcript L3366, L3371; original matcher at L294). windows-port-audit has no
hook section. This skill makes that hand check one command.

## Procedure
1. Static pass first: `python hook_preflight.py PATH/.claude/settings.json --no-run`. Every FAIL is a hook that will
   misbehave on this machine; fix the settings (name `python`, write `Write|Edit|MultiEdit`, fix the script path).
2. Write the violating events the hook exists to stop, as a cases file (Write tool; JSON holds backslashes). Use
   `{TMP}` for paths and `files` for fixtures; each case's fixtures are written just before that case runs.
   `examples/autotrade_cases.json` holds six for C:/Autotrade's two hooks (GT35 and the judge Bash guard).
3. Full pass: `python hook_preflight.py PATH/.claude/settings.json --cases cases.json`. Hooks run one at a time, cwd =
   a temp folder, `CLAUDE_PROJECT_DIR` = the project. Built-in benign events (Bash `echo hello`, Write/Edit/MultiEdit/
   Read on a temp note) run for every tool the matcher names and must exit 0.
4. Read the result: a violating case that exits 0 is a guard that guards nothing; exit 1 is a NON-blocking error
   (Claude Code blocks only on exit 2); a benign case that exits 2 would stop ordinary work.
5. `HOOK PREFLIGHT: FAIL 0` is the bar before the settings change is committed. A WARN "no violating case" means you
   have not yet shown the hook can block: add a case (plant-the-bug's rule applied to guards).
6. The hook scripts are only read and run; the tool writes only inside its temp folders.

## The tool
```
python .claude/skills/hook-preflight/hook_preflight.py .claude/settings.json   # GithubMaster: FAIL 0 (2026-12-13)
python hook_preflight.py C:/Autotrade/.claude/settings.json --cases examples/autotrade_cases.json
python hook_preflight.py SETTINGS.json --no-run              # static checks only
python hook_preflight.py --selftest
```
Expected (the real settings, 2026-10-16):
```
PASS PreToolUse[Write|Edit|MultiEdit] python ".../no_test_weakening.py": violating: Edit removes def test_b: exit 2, expected 2 | TEST_WEAKENING: removes test_b
PASS PreToolUse[Bash] python ".../judge_bash_guard.py": violating: judge redirects into a file: exit 2, expected 2 | JUDGE_READ_ONLY: ...
HOOK PREFLIGHT: FAIL 0, WARN 0
```
(10 runs: 4 built-in benign, 6 cases.) The GT35 Linux shape (python3, comma matcher, onFailure block) gives
`HOOK PREFLIGHT: FAIL 1` - "`python3` on Windows ... would block every matching call" - and a WARN for the comma matcher
(FAIL 2 until 2026-12-25: today's Claude Code reads commas as a list, an older one matches no tool).

## Proof
- Selftest: 13 PASS lines (comma matcher, a tool's old name, missing interpreter with block, missing script, benign exit 0, violating
  exit 2, exit 1 judged non-blocking, a violation exiting 0 is FAIL, $CLAUDE_PROJECT_DIR expanded, per-case fixtures,
  --no-run, clean exit 0).
- Planted 5, caught 5 (first round 4 of 5: `rc == expect` -> `rc in (0, 2)` survived, a MISSING TEST; the
  "missed violation" case was added and kills it).
- The real run found a bug in the tool's first draft: all cases' fixtures were written before any ran, so GT35's
  "Edit removes def test_b" saw the next case's file and exited 0. Fixtures are now written per case.

Pairs with windows-port-audit and windows-gotchas (the python3 / ./script family), guard-respect (what to do when a
hook blocks you), plant-the-bug (a guard is proven only by a case it blocks), update-config (editing settings.json).

## Original description

Check a Claude Code .claude/settings.json hook BEFORE it goes live on this Windows PC - the interpreter resolves on PATH (python, never python3), the matcher is a regex in A|B form (not commas), script paths exist after $CLAUDE_PROJECT_DIR expands, and onFailure block plus a missing interpreter is called out because it would block every edit - then RUN each hook with a benign event (must exit 0) and your violating events (must exit 2, since exit 1 does not block). Ships hook_preflight.py. Use this whenever you land, install, edit or review a PreToolUse/PostToolUse hook, a hook arrives from a cloud or Linux branch, a guard seems to block nothing or everything, or Max asks to add a guard, a hook, or an automatic check on tool calls.

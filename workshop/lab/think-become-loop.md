# THINK-BECOME loop: a reading of one prompt, and its first two rounds

The prompt: `THINK-BECOME_shout-joy/meta-test=githubmaster(compression algorithim mode>loop+alphathought-feel loop)//GITHUBMASTER`.
Max wrote it in Claude's own shorthand and asked Claude to interpret it. This is that interpretation, run once on
this repo (2026-12-04).

## The words, as one system

| Word | Read as | The concrete job |
|---|---|---|
| THINK-BECOME | think about the system until you hold its point of view | judge GithubMaster from the inside, as its builder would |
| shout-joy | say out loud what works and why | name real strengths, not only faults |
| meta-test | test the tests | a green run must prove something: break a piece on purpose and see what notices |
| compression algorithm mode | same meaning, fewer bytes | find what costs size and session tokens without carrying meaning |
| `>` loop | one step's output feeds the next | compress, test, meta-test, compress again; stop when nothing shrinks |
| alphathought-feel loop | each round has a logic pass and a gut pass | "is this true?" then "does this sit right?" before acting |
| //GITHUBMASTER | scope | this repo only |

One sentence: become GithubMaster, shout what is strong, test whether its tests mean anything, then shrink it in a
loop where every round passes both a reasoning check and a gut check.

## Round 1

- Tests: `pytest` 34 passed (8 min). Doctor: NOT ALIVE, 4 faults. So a green pytest did not mean a healthy repo.
- Strong: pytest skips `archived`, `fixtures` and `scratch`; the README is one table of "you want, run"; one `ghm`
  command is the interface's own compression.
- Bytes: `workshop/archived` is 158 MB tracked, 7,799 of 13,646 tracked files (before this note), and nothing in CI, hooks or the
  constitution uses it. `graphify-out/` (34 MB, 76 MB after the round-2 rebuild) is git-ignored, so it costs only local disk.
- Gut check: archiving was a choice, so the cut is moving it out, not deleting it unread.

## Round 2

- Doctor faults fixed: a `__pycache__` left by a pytest run without `-B` was removed. The code graph was rebuilt
  (`graphify update . --force`). The two failed cloud preset steps both exit 0 when re-run, so the failure was only at
  setup time. The receipt (`.git/cloudGHM.json`) held no `why`, so the cause is not known; its `failed` list was emptied by hand and the two steps moved under a `rerun` key. Doctor: ALIVE, 0 faults.
- Meta-test: `secrets.write` was changed to never block (`if not found:` to `if True:`). Its own selftest failed and
  `benchGHM.py --selftests` failed (1 of 265). No pytest test touches a guard. The guards are held by the bench, not
  by pytest, and that holds. The mutant was put back.
- Found: `presetGHM.py apply sure-quality <repo> --local` printed "no tracked file touched", yet it changed three
  tracked files (`.claude/bin/leanp.py`, `.claude/hooks/hookkit.py`, `.claude/preset.txt`). The `--local` promise is
  not kept: `loadout/presets/presetGHM.py:255` prints the line, and its selftest checks only `tracked.txt`, so it misses
  this.
- Not done: removing `workshop/archived` (7,799 files) was blocked by the session's permission check. It waits on Max.

## Next round

1. Done on master (`cce0116b`): `preset apply --local` no longer writes a file git tracks.
2. Done on master (`caad42e9`): the cloud setup's preset failed because memory.clock's selftest made a signed commit.
3. Open: move `workshop/archived` out. It stays in history at commit `0c5a3e0e`.

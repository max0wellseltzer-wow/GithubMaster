# Build B (2026-12-18): per-tool-call token cuts (#6 #7 #8 C8 #9 #4 #12)

#6 EXTENDED loadout/kits/find/reads/reads.hash/reads_hash.py : `python -B loadout/kits/find/reads/reads.hash/install.py --selftest` → READS HASH OK
   New `--advise` flag (or GHM_READS_HASH=advise): Crucible's "advise only, never block". The Read runs; the session gets
   "[reads.hash] X is unchanged since your read #N this session ...". Default (refuse) mode unchanged; 5 new selftest checks.
   Live payload (2 reads of README.md, --advise): 1st silent, 2nd → "unchanged since your read #1 this session".
#7 SKIPPED (already built and wired) loadout/kits/shrink/trim/trim.pointer : in .claude/settings.json PostToolUse Bash|PowerShell, LIMIT 6000 B, KEEP 4000 B.
   Bench the idea asked for (149 Bash results in this machine's 8 transcripts, scratch script, not a piece):
   over 2000 B: 93 (259,779 B above); 4000 B: 47 (134,018 B); 6000 B: 31 (57,315 B); 8000 B: 11 (16,865 B); 16000 B: 0.
   `trim_pointer.py --rate .` → "0 cuts, 0 read back" (no cut ledger here), so the read-back cost of a lower limit is not measured.
#8 BUILT loadout/kits/find/graphify/graphify.route/ : `python -B loadout/kits/find/graphify/graphify.route/install.py --selftest` → GRAPHIFY ROUTE OK
   PreToolUse Grep|Glob, advice only. Sharper than written: `def X`/`class X` → `graphify def X` only; `X\(` → `graphify callers X`;
   bare `X` → both; symbol Globs (`**/Router.py`) too; stop words, regexes, phrases, <3 chars silent; once per symbol per session.
   Crucible restriction kept: silent unless graphify-out/graph.json mtime >= HEAD commit time, and silent without graphify on PATH.
   Live: Grep "compactions" → advice (graph 1797581325 >= HEAD 1797580872). `graphify def compactions` measured 0.45 s, one line.
#C8 BUILT (inside graphify.route) : selftest above checks agree row + a forced graph miss → "1 disagreements".
   Every 20th advice runs `graphify def X` and `git grep -nwE "(def|class|...) X"`, appends file sets to .git/graphify-route-twin.jsonl.
   `graphify_route.py --ledger .` → "graphify.route twin: 0 samples, 0 disagreements, staleness rate n/a; keep sampling (0/100)";
   at 100 samples with 0 misses it prints "retire the twin (C8 null holds)".
#9 BUILT loadout/kits/find/reads/reads.deckx/ : `python -B loadout/kits/find/reads/reads.deckx/install.py --selftest` → READS DECKX OK
   PreToolUse Read, advice only; whole read (no offset/limit) of a file over 300 lines (GHM_DECKX_LINES), once per real path
   per session, only with `deck` on PATH; names `deck x outline F` and `deck x show F NAME`. Advice-only partner of reads.outline (which refuses).
   Live: Read loadout/kits/hookkit.py → "[reads.deckx] loadout/kits/hookkit.py is 1,077 lines: `deck x outline ...`".
#4 EXTENDED loadout/kits/limit/skills/skills.shelf/install.py : `python -B loadout/kits/limit/skills/skills.shelf/install.py --selftest` → SKILLS SHELF OK (...)
   New `--bytes`: listing bytes of the repo's own skills, listed vs shelved, from skillOverrides (no transcript needed).
   Measured here: `install.py . --bytes` → "49 skills, 17,570 B if all listed; 38 listed 12,873 B; 11 shelved 4,697 B saved per request".
   (28 skillOverrides exist; 17 are not repo skills.) `install.py . --plan` → "0 sessions read" (cloud transcripts sit under
   -home-user, not the repo's path), so a usage-based shelf of more skills is not measurable in this container.
#12 BUILT workshop/research/2026-12-18_full-use/agents_models.py : `python -B .../agents_models.py --selftest` → AGENTS MODELS OK
   `agents_models.py .` → apex-reader haiku 886 B ok; apex-worker sonnet 974 B ok; lean-reader haiku 630 B ok; lean-worker sonnet 569 B ok.
   Flags a reader not on haiku (CHEAPER?) and a missing model line (INHERITS). All 4 helpers ok: idea #12's "ALREADY DONE" holds.

Checkup: `python -B workshop/bench/checkupGHM.py` → "42 checks, 7 faults"; none name my files except two `map` rows
(graphify.route, reads.deckx not in PIECES.md: the integrator's --map). Other faults belong to other builders (cache.startpack, loom/*).
Hooks all fake-payload tested via stdin (outputs above). No settings, stacks, PIECES.md or commits touched.

WIRING:
- settings PreToolUse matcher "Read": `python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/reads_hash.py" --hook --advise` (install reads.hash, then add --advise to its line; its installer writes --hook only)
- settings PreToolUse matcher "Read": install reads.deckx (`python loadout/kits/find/reads/reads.deckx/install.py <repo>`)
- settings PreToolUse matcher "Grep|Glob": install graphify.route (`python loadout/kits/find/graphify/graphify.route/install.py <repo>`)
- stacks: add graphify.route and reads.deckx to `deck` stack (both need external tools: graphify, deck) and to `savers`/`full`
- stacks: reads.hash with --advise beside reads.once in `savers` would double-speak on the same re-read: pick one per stack (advise = Pre, once = Post swap)
- loadout/README.md program rows: graphify.route needs `graphify`, reads.deckx needs `deck` (both silent without, not refusing)
- benchGHM.py --map (new: graphify.route, reads.deckx); then `--stack graphify.route reads.deckx` to prove the pair
- #12 script lives in research/; promote to `ghm` subcommand or workshop/bench only if the integrator wants it there

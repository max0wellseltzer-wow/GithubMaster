# fractal-memory — load less, think less

Two new file types + one tool (`fz.py`, Python 3, no installs).

| file | what | why it saves |
|---|---|---|
| `*.fzm` | **Fractal Zip Memory.** Many notes packed into one file, in layers | Claude loads the tiny core (~4%), then fetches only the nodes it needs |
| `*.brace` | **Thinking brace.** A ready-made reasoning path for a repeat task | Claude follows the steps instead of re-thinking them every session |

Built from 3 skills in `../skill-library/` (largest library, 2,554 skills):
- `memory-tiers-map` → the layers: core (L1) / recall (L2) / archive (SRC pointer)
- `context-prefix-chunks` → every node key starts with `file>heading`, so search finds it
- `token-thrift` → `save-tokens.brace`: answer first, drop unasked work

## Folder map
- `fz.py` — the tool Claude uses (pack, peek, find, get, brace, cards, repack)
- `apply-save-mode.ps1` — one button on Windows: runs wire, githook, preset apply, start-up cost before/after
- `free.py` — commands YOU run; cost zero Claude usage (status, repack, githook, wire, startup-cost, skill-rent, mine, usage)
- `packs.txt` — which notes go in which pack; `fz.py repack` reads it
- `packs/` — the built packs: `brain-core.fzm`, `handoffs.fzm`, `skills.fzm` (2,553 skill cards)
- `statusline.py` — free status line: model, context bar, cost, a nudge to /clear at 60% (`free.py wire` sets it if you have none)
- `hooks/session_start.py` — prints the core at session start (repacks stale packs first, free)
- `hooks/prompt_brace.py` — on each prompt, injects a matching `.brace` (prints nothing if none match)
- `SPEC.md` — exact byte format of `.fzm` and `.brace`
- `braces/` — the `.brace` files (one task type each)

## Turn it all on (you, once per computer; no Claude usage)
One button (Windows): `cd C:\brain` then `powershell -ExecutionPolicy Bypass -File fractal-memory\apply-save-mode.ps1` (add `-Preset x-apex` for the cheapest measured preset). It runs steps 1-4 below and prints start-up cost before and after.
1. `python fractal-memory/free.py wire` — adds the 2 hooks to `.claude/settings.json`
2. `python fractal-memory/free.py githook` — repacks memory after every commit
3. `python ../GithubMaster/loadout/presets/presetGHM.py apply lean-long .` — the GithubMaster preset
4. `python fractal-memory/free.py startup-cost` — see what a new session loads
5. `python fractal-memory/free.py skill-rent` — which installed skills cost tokens every request but are never used; prints settings to paste (check key names with `/skill-doctor` first)
6. `python fractal-memory/free.py mine` — repeated tool-call chains in your transcripts; each is a brace to write

## Use it, step by step (run from the `brain` repo root)
1. Pack notes: `python3 fractal-memory/fz.py pack brain/CLAUDE.md brain/savings/*.md -o PACK.fzm`
2. Check nothing was lost: `python3 fractal-memory/fz.py verify PACK.fzm` → must say `VERIFY OK`
3. Start of session, load only core: `python3 fractal-memory/fz.py peek PACK.fzm`
4. Need a detail? Search: `python3 fractal-memory/fz.py find PACK.fzm cache price`
5. Load just that node: `python3 fractal-memory/fz.py get PACK.fzm KEY`
6. Before a repeat task, grab its brace: `python3 fractal-memory/fz.py brace "save tokens on this session"`
7. See savings: `python3 fractal-memory/fz.py measure PACK.fzm`
8. Get the original files back: `python3 fractal-memory/fz.py unpack PACK.fzm OUTDIR`

## Measured (2026-11-25, 35 notes: brain/CLAUDE.md, CONTEXT.md, START-HERE.md, savings/, handoffs/)
Token numbers are chars/4 ESTIMATES, not API counts.
| load | bytes | est. tokens |
|---|---|---|
| all 35 source files | 244,067 | ~61,000 |
| core only (`peek`) | 10,113 | ~2,500 (96% less) |
| core + 3 nodes (typical) | ~14,000 | ~3,500 (~94% less) |
| whole `.fzm` file | 264,911 | ~66,000 (8% MORE — index cost) |

Honest notes:
- The phrase-zip layer (§n dictionary) only saved ~1.4% net on these notes: prose here repeats little. The big win is
  **layered loading**, not compression. Never `cat` a whole `.fzm`.
- Pack is lossless: `verify` checks sha256 of every rebuilt file.
- A `.brace` saves thinking only if its task really repeats. No match → tool says `NO BRACE`.

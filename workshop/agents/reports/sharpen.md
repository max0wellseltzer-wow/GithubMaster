# sharpen, 2026-12-30

**Not DONE.** The selftest target holds. `verify.failed` does not. Nothing is committed or pushed, because this
session was not allowed to. Get the work out of the run log before the upload expires (30 days): item 1 below.

## Targets

| target | before | now | holds |
|---|---|---|---|
| guards.unnoticed <= 12 | 62 (274 of 336 noticed) | 4 (332 of 336) | yes |
| verify.failed == 0 | 0 (the launcher's count) | 3: gate, checkup, strain | no |

- `python -B workshop/research/2026-12-26_wave-system/forged.py` now ends: "332 of 336 faults noticed, in 42 scripts;
  mute: 42 of 42; not tried, selftest fails in the copy: none".
- `python -B workshop/bench/verifyGHM.py` ends: "VERIFY FAILED: gate, checkup, strain".

| failed proof | its line | mine? | what clears it |
|---|---|---|---|
| checkup | "46 checks, 6 faults" | **yes** | Six pieces I edited have installed copies in `.claude/hooks/`. Writing there was denied. Six copy commands, in item 1. Not run with the copies in place. |
| gate | "SELFTESTS FAILED (1 of 769): kits/reflex/moments/moments.base/install.py" | no | Fails the same way on an untouched copy of f81a7fb2e. See item 4. |
| strain | "envdump.refuse ... swollen 10.0 s no answer in ten seconds" | no | `strainGHM.py envdump.refuse` alone: 7.9 s, STRAIN OK, on my branch and on the untouched copy. It failed in both full runs of verify, so expect the judge to see it too. |

`python -B workshop/bench/provenGHM.py --quick` ran 770 and failed only the moments one, so all 32 edited selftests
pass. Run on Linux only.

## What changed
32 files, 217 lines added, 10 replaced by longer versions of themselves. Selftest code and test data only: no
guard or check behaves differently, and no assertion was removed. Every piece you listed is done.

The 4 faults still unnoticed:

| piece, line | why it is left |
|---|---|
| guard.running 80 | No event could tell them apart: a refused Windows snapshot reads as empty either way (from reading; not run on Windows). |
| guard.fence 63 | No event could tell them apart: `git blame -L 0,0` fails, which gives the same empty answer. |
| rebuild.judge 176 | A timeout of 150 or 151 seconds. A test would have to wait for it. |
| guard.shortcut 106 | A limit of 50 or 51 copies. A test would only repeat the number. |

Three new cases do repeat a size limit, because it sets what a session pays to read: claims.answers (4 questions,
120 characters), claims.flow (160 and 200 characters), claims.files (5 names). Drop them if you count that as weak.

## Pull requests
None.
- `git commit` was denied. `.claude/settings.json` lists `git commit` and `git push` under "ask", and the launcher
  runs with `permission_mode="dontAsk"` (`workshop/agents/agentsGHM.py:690`), so "ask" means no.
- `cp` into `.claude/hooks/` and Edit there were denied too. I did not look for another way around either.

## Left, and the one step for each

### 1. Get the work out
Download the artifact `agent-sharpen` from the workflow run and unzip it. In that folder:

```
python -c "import json,sys; d=[json.loads(l).get('data') for l in open(sys.argv[1],encoding='utf-8')]; p=[x['tool_use_result']['file']['content'] for x in d if isinstance(x,dict) and isinstance(x.get('tool_use_result'),dict) and str(x['tool_use_result'].get('file',{}).get('filePath','')).endswith('sharpen.patch')]; open('sharpen.patch','wb').write((p[0].rstrip(chr(10))+chr(10)).encode('utf-8'))" runs/sharpen-2026-12-30T221513.jsonl
```

I ran this on the live log: the result matched the patch byte for byte, and `git apply --check` accepted it on an
untouched f81a7fb2e. Then, in a GithubMaster checkout on a new branch:

```
git apply sharpen.patch
cp loadout/checks/claims/claims.files/claims_files.py .claude/hooks/claims_files.py
cp loadout/checks/claims/claims.tests/claims_tests.py .claude/hooks/claims_tests.py
cp loadout/checks/guard/guard.seal/config_seal.py .claude/hooks/config_seal.py
cp loadout/guards/edit/edit.near/edit_near.py .claude/hooks/edit_near.py
cp loadout/checks/law/law.edge/law_edge.py .claude/hooks/law_edge.py
cp loadout/checks/sweep/sweep.hookfiles/sweep_hookfiles.py .claude/hooks/sweep_hookfiles.py
python -B workshop/bench/verifyGHM.py
```

### 2. Agent runs cannot deliver
Any agent launched this way will hit the same denial. The fix is in the launcher or the settings, which are not mine
to edit: allow commit and push for agent runs. The launcher already refuses pushes to master and to other prefixes.

### 3. A real hole in guard.rmroot (not fixed: it changes behaviour)
Asked through its hook, with nothing run:
- `git clean -fdx ~` is refused
- `git -C ~ clean -fdx` is let through
- `git -C / clean -fdx` is let through

It should follow `git -C <folder>` for `clean`, with those three lines added to its selftest.

### 4. The moments selftest depends on the machine's history
`moments.json` holds a table that antigram builds from past shell commands on the machine: 0 in the committed file,
146 here. It passed before this session existed and fails after. The judge measures again after the session, so it
will probably count this one too. Fix: `build()` in `moments.base/install.py` should give antigram an empty history.
Do not run `install.py build` here to silence it, which would commit this machine's history into the table.

## Also worth knowing
- The code graph is off: graphify is not installed (`uv tool install graphifyy[mcp]`).
- RTK is off: rtk is not installed, so command output is not shortened (`ghm ready --install-tools`).
- The dupes.graph guard refused a helper name already used elsewhere. I wrote no helper: the code sits inside
  `selftest()`.
- I used `/tmp` for an untouched clone and three small probes. Nothing there is needed.
- At the end, claims.files asked why CLAUDE.md, CONSTITUTION.md, config/twins-allowed.txt, config/renames.txt and
  manual.py were not touched. Those are on the list of files I must never edit: it read a "never edit" list as asks.
  None of them was changed (`git status --short`). Worth a fix in claims.files.
- Extra items: none, because one target does not hold.

## Decisions for you

| # | what it means | what you type | when | recommended |
|---|---|---|---|---|
| 1 | The work exists only in the run log | the commands in item 1, or "1: apply it" to a session that has the artifact | NOW | do it, then open a draft PR |
| 2 | Agents cannot commit or push | "2: yes" | NOW | allow both for agent runs only |
| 3 | `git -C ~ clean -fdx` gets past guard.rmroot | "3: fix" | NOW | fix it, with its three test lines |
| 4 | The moments selftest changes with machine history | "4: fix" | LATER | give `build()` an empty history |
| 5 | Three tests repeat a size limit | "5: keep" or "5: drop" | LATER | keep |
| 6 | envdump.refuse takes 7.9 s of its 10 s on the strain case | "6: look" | LATER | look when strain next fails |

Reply line for the NOW items:

> 1: the artifact is downloaded, apply it, copy the six hooks, verify, open a draft PR. 2: yes. 3: fix.

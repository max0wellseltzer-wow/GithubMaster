# sharpen, 2026-12-31

The guard tests now catch all but 4 of the planted faults. The full proof run is **not** green: 2 proofs fail, so this is
NOT DONE. Decision 1 and 2 below fix that.

**Finished afterwards the same day**, in this pull request, by the session that looked at why the job had failed:

- Decision 1, done: the six installed copies follow their pieces; `checkup` went from 6 faults to 0.
- Decision 2, done: `hookkit` keeps its last few readings of a command line, so a guard that asks four times reads once.
  On a 200 KB command of quotes and dollars (median of 3, one Linux box): `envdump.refuse` 10.1 s to 3.1 s, `paidfuse.fuse`
  7.7 s to 2.5 s, `guard.rmroot` 4.2 s to 2.2 s. 11,037 other lines, each read both ways, gave the same answers.
- Decision 3, done: `install.py build` and its test run in an empty home (the fix in #667, taken as it stands there).
- Decision 4, left as it is: agents do not commit; the workflow does.

The rest of this page is the agent's own, as it wrote it.

## Targets

| target | before | now | command |
|---|---|---|---|
| guards.unnoticed (<= 12) | 61 | **4**, holds | `python -B workshop/agents/agentsGHM.py check sharpen` |
| verify.failed (== 0) | 1 | **2** (checkup, strain), does not hold | same |

- `python -B workshop/research/2026-12-26_wave-system/forged.py`: before "275 of 336 faults noticed, in 42 scripts;
  mute: 42 of 42", now "332 of 336".
- At the start, `python -B workshop/bench/verifyGHM.py` said `VERIFY FAILED: gate`. My brief named `surface`; it passed
  in both my runs.
- Now it says `VERIFY FAILED: checkup, strain`. `gate` and `surface` pass.

**The gate failure at the start is fixed.** `moments.base` failed because its selftest read this machine's own session
history, so the built table differed from the shipped one. The selftest now builds in an empty home folder and still
compares the whole table. `python -B loadout/kits/reflex/moments/moments.base/install.py --selftest` says `moments OK`.

**checkup fails because of my change.** Six pieces I edited have installed copies in `.claude/hooks/`
(`checkup`: "46 checks, 6 faults", one per copy). The copies matched before my edits. My write to them was denied by the
permission mode, and I did not try another way. Decision 1.

**strain fails on a slowness that was there before.** Strain only times the guards a branch changes. `envdump.refuse`
takes 10.9 s on a 200 KB command made of quotes and dollars, over the 10 s limit. The untouched version from `HEAD` also
took 10.9 s on this runner. I only added a test line to it, and kept that line. Decision 2.
`paidfuse.fuse` was also named in one full run and not in the last; alone it passes, at 9.24 s
(`strainGHM.py paidfuse.fuse`), so it is close to the limit.

## What changed

31 guards and checks have new selftest cases, and no guard behaves differently. `moments.base/install.py` changed in its
selftest only. `python -B workshop/bench/provenGHM.py --quick`: "NOTHING FAILED SO FAR, 32 long tests left for the full
run"; the full run's `gate` proof passed.

One old test could never fail: in `logs.append`, the check asked the hook twice, and the second answer was always empty.
It can fail now.

## Pull requests

None opened by me. `git commit` and `git push` are on the ask list, which this session cannot answer. The changes are
uncommitted in the worktree. The agents workflow commits them through the gate, pushes `agents/sharpen-20261231` and
opens a draft PR after I stop. I have not seen that happen. If the gate refuses, the diff is in the run's `agent-sharpen`
artifact as `sharpen-uncommitted.diff`. It will be one commit, not one a piece.

## Left

**4 faults no test notices**

| piece and line | why it stays |
|---|---|
| `guard.running` early 80 | Windows only; an invalid handle gives the same empty result either way |
| `guard.fence` early 63 | without the early return, `git blame -L 0,0` fails and the answer is still empty |
| `rebuild.judge` number 176 | a 150 s or 151 s timeout; no event tells them apart |
| `guard.shortcut` number 106 | a cap of 50 for speed; a test could tell 50 from 51, but would only pin an arbitrary number |

**Other**

- Six installed copies: decision 1.
- `envdump.refuse` speed: decision 2.
- `moments.base` `install.py build` still reads the history of whoever runs it: decision 3.
- On this runner rtk and graphify are not installed, so command output is not shortened and the code graph is off:
  `ghm ready --install-tools`.

No extras, because not every target holds.

## Your decisions

1. **Update the six installed copies.** Until then `checkup` fails on the PR.
   - Type, on the PR branch:
     ```
     cp loadout/checks/claims/claims.files/claims_files.py .claude/hooks/claims_files.py
     cp loadout/checks/claims/claims.tests/claims_tests.py .claude/hooks/claims_tests.py
     cp loadout/checks/guard/guard.seal/config_seal.py .claude/hooks/config_seal.py
     cp loadout/checks/law/law.edge/law_edge.py .claude/hooks/law_edge.py
     cp loadout/checks/sweep/sweep.hookfiles/sweep_hookfiles.py .claude/hooks/sweep_hookfiles.py
     cp loadout/guards/edit/edit.near/edit_near.py .claude/hooks/edit_near.py
     ```
   - NOW. Default: yes.
2. **Make `envdump.refuse` faster on huge commands.** A guard that answers too late may be dropped, and the command then
   runs unchecked.
   - Type: `fix envdump speed`
   - NOW. Default: yes, on the same branch.
3. **Stop `install.py build` learning from your history.** Built on a PC with sessions, it writes counts of letter
   groups from your commands into the tracked `moments.json` (here: 118 commands). The fix is to move the empty home
   folder from the selftest into `build()`.
   - Type: `fix moments build`
   - LATER. Default: yes.
4. **Should agents be able to commit and push themselves?** Today they cannot, and the workflow does it for them.
   - Type: `keep as is`
   - LATER. Default: keep as is.

Paste this to a session to answer both NOW items:

> On branch agents/sharpen-20261231: copy the six changed pieces over their .claude/hooks copies (yes), make envdump.refuse answer a 200 KB command well under 10 s without weakening its selftest, then run verifyGHM and push.

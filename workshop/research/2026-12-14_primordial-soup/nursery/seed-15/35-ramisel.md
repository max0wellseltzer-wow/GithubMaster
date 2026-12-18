<!-- rank 35; operator horizontal (L2); generation 1; parents: deck:work/exp.py x deck:commands/cpp.py x piece:layout.project; roots: deck:commands/cpp.py, deck:work/exp.py, piece:layout.project; fitness 0.2628 = novelty 0.572 x heredity 0.382 x (0.6 + density 0.447) x (1 + outcross 0.15) -->
# prout
"""Experiments with the guards that keep a winner honest (Max's EVO v0.1, HARNESS_COMPENDIUM sec. 5, THE_IMPORT_LOOP,
THREE_INSTRUMENT stopping rule). For the hundreds of experiments on how to run Claude sessions.
- Pre-registered: `deck exp new NAME --metric M --better higher|lower --predict V --budget N` is written before any
result; the prediction and budget cannot change after the first try.
- Every try counts: the tries log keeps each variant and value; nothing is dropped, so a best-of-N is judged as one.
- Noise floor: tries marked --noise (a blind change, a shuffled input, a re-run of the baseline) set the ceiling a
champion must beat. Best of N noise tries is the bar (EVO 3e: the champion must not pass more than chance does).
- Stopping rule: the run stops at the budget; `deck exp show` says WIN, NOT BEYOND NOISE, NO NOISE CONTROL or OPEN.
- Plateau pause (Recurrence Engine: paused after nine straight negatives, with a stated resume gate): after
--plateau N (5) real tries in a row that do not beat the champion, more tries are refused until one is given with
--resume WHY (the new object or evidence that makes the next try different).
- Prediction diff: the pre-registered value against the champion's, so a post-hoc story is visible.

## transferred from ghm:piece:layout.project
python <GithubMaster>/loadout/guards/layout/layout.project/install.py <repo>
There is one layout guard, ../guard.py. This piece holds no guard code: it copies that file to
python install.py --selftest
One layout guard per workspace: refuses a repo that already has one (.claude/guard.py, from seed).
Install the layout guard with the project layout (the folders starts/project/project.base lays out), and wire it.
Safe to run again; it only adds. Run again on an older workspace, it replaces the old guard file.

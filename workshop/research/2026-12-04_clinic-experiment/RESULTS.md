# Clinic experiment, 2026-12-04: acupuncturist, acupuncture, or a hybrid?

Question: master gained `acupuncturistGHM.py` (the workspace's state) while PR 197 added `acupunctureGHM.py` (the
last session's transcript against the workspace's norm). Which is more worthwhile, or is a hybrid better?

Re-run: `python workshop/research/2026-12-04_clinic-experiment/clinic_experiment.py . [--before <old acupuncturistGHM.py>]`

## Method

17 throwaway workspaces, each with one planted fault (a git repo with a remote, plus seven made-up session
transcripts in a private CLAUDE_CONFIG_DIR), and a clean control. A tool "catches" a fault when its output has a
line the control's output lacks, with digits and the workspace's path masked. (The first run did not mask the path,
and every tool "caught" everything. Unmasked, the method was broken; it is reported because it was caught.)

## Planted faults, caught by

| fault | acupuncturist (master) | acupuncture (PR) | hybrid (acupuncturist + pulseGHM) | coroner | pulmonologist | allergist |
|---|---|---|---|---|---|---|
| lock, midway, detached, unpushed, stash, bulky, claudemd, scratch (8) | 8 | 0 | 8 | 0 | 0 | 0 |
| cold cache rewrite, hook bloat, Stop send-backs (3) | 0 | 3 | 3 | 0 | 0 | 0 |
| huge results, a file reread, helper tokens (3) | 0 | 3 | 3 | 0 | 3 | 0 |
| 3 compactions | 0 | 0 | 1 (new `breath` point) | 0 | 1 | 0 |
| an error in 3 sessions, a session that died failing | 0 | 0 | 0 | 2 | 2 | 1 |
| **caught of 17** | **8** | **6** | **15** | 2 | 6 | 1 |
| median run, s | 0.05 | 0.07 | 0.09 | 0.06 | 0.06 | 0.06 |
| output when it fires, bytes | 170 | 254 | 197 | 246 | 626 | 271 |

- acupuncturist and acupuncture overlap on **0** of 17 faults: each sees what the other cannot.
- hybrid + coroner (both already start hooks in GithubMaster's own settings): **17/17**, with no new hook.
- pulmonologist overlapped the pulse on 3 of its 6 points, but runs only on demand.

## The norm rule under natural variation

How often does a rule fire on an ordinary session drawn from the same lognormal spread as its 10 predecessors
(false alarm), and on one at 3x or 5x the typical value (a real leak)? 6,000 draws per cell.

| spread sigma | 2x median (PR's first rule): false / 3x | 3x median | above all 10 | log z > 3 | **above all 10 AND 2x median (adopted)**: false / 3x / 5x |
|---|---|---|---|---|---|
| 0.3 | 1.8% / 89.5% | 0.1% / 50.7% | 8.9% / 96.6% | 2.6% / 73.6% | **1.6% / 88.7% / 99.8%** |
| 0.5 | 9.5% / 78.4% | 2.0% / 49.9% | 9.2% / 72.5% | 2.5% / 36.8% | **6.1% / 68.2% / 91.9%** |
| 0.8 | 20.5% / 67.7% | 9.7% / 49.3% | 8.2% / 44.4% | 2.5% / 17.9% | **7.8% / 43.6% / 65.8%** |
| 1.2 | 28.5% / 61.6% | 18.7% / 49.4% | 8.9% / 29.5% | 2.8% / 10.3% | **8.8% / 29.4% / 43.3%** |

"Above all 10" bounds false alarms at 1 in 11 whatever the spread; "and 2x the median" keeps the 2x rule's catch
rate where sessions are steady. Trade: on very uneven workspaces a real 3x leak is caught less often (29% at
sigma 1.2). The rule is a choice for a start hook, where a false alarm costs every session's attention.

## Decision taken

The hybrid: `acupunctureGHM.py` became `pulseGHM.py`, read by the acupuncturist as its `flow` meridian (one start
hook, one told-once memory); the adopted rule; a `breath` point for compactions. The separate
`checks/acupuncture/acupuncture.base` piece is gone. `ghm pulse` runs `pulseGHM.py` alone.

## Not known (the decider)

The real spread (sigma) of results, hooks and cache rewrites between sessions in a real workspace: it decides
whether the pulse catches most leaks (sigma 0.3: 89%) or few (sigma 1.2: 29%). This container held one transcript.
The measurement: on a PC with 20+ sessions in one workspace, the standard deviation of log(results bytes) over
`usageGHM.rows_for(<repo>)`.

All transcripts here are made up; 17 plants are one per kind, so "caught" is a capability, not a rate.

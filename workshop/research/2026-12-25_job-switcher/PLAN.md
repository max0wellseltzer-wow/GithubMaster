# Plan: the right setup for each kind of job

Max, 2026-12-25: "build something that (depending on the job type GHM is confronted with) automatically switches us
between diffrent presets from a well organized process using a well-crafted and step by step thought out system", and
"set up future sessions to do these tasks extremly well".

**A session given this file:** do the first stage below whose status is `open` and whose gate is met. That one stage,
nothing after it. Then follow "Before you stop". `keel` stays the default until a stage here proves otherwise.

## Status

| Stage | Status | Gate | Costs money |
|---|---|---|---|
| 1 Which jobs Max really does | open | none (part B needs Max's PC) | no |
| 2 Measure keel against its best rival | open | Max's yes to the price | yes, about $20 |
| 3 Decide: is a switcher worth building | open | 1 and 2 done | no |
| 4 Build the switcher | open | 3 said BUILD | no |
| 5 Test it against plain keel | open | 4 done, Max's yes to the price | yes, price it in stage 4 |
| H Does `route.hands` belong in keel (stands alone) | open | PR 587 merged, Max's yes to the price | yes, one pair of runs prices it |

## What is known (2026-12-25; rerun the command, do not trust the copy)

`python -B workshop/bench/crownGHM.py status keel spark-long bone-layers lean-long frugal bare`

| Exam (kind of work) | Best evidence |
|---|---|
| headroom (a working session, haiku) | keel $0.145, 12/12 right; bone-layers $0.159, 6/6; spark-long $0.175, 11/11; lean-long $0.148, 89%; bare $0.259, 68% |
| memory (across sessions) | keel $0.023, 97%, 8 runs; bone-layers $0.029; spark-long $0.034, 100%, 4 runs; bare $0.035, 100%, 3 runs |
| long-cloud (long sessions, sonnet) | keel: NO RUNS. lean-long $0.82, 89%, 38 runs; bare $0.96, 85%, 20 runs |
| recall (finding things, haiku) | keel: NO RUNS. lean-long $0.0026; frugal $0.0028; spark-long $0.0029; bare $0.0048, 175 runs |
| hard-cloud (hard edits, haiku) | keel: NO RUNS. bare 22% right in 9 runs |

Rows come from different days, so they are hints, not verdicts (trap 3). keel looks best on two kinds of work and is
unmeasured on three. Its rows are also from before it was repaired on 2026-12-24 (`keel.json`, "measured"), so today's keel
has none. No exam covers review, research, planning or docs.

## What already exists: extend it, never build a second

| Need | Is |
|---|---|
| tell the job from a prompt, no tokens | `loadout/kits/limit/situations/situations.router/` (`situation.py pick "<prompt>"`, 12 jobs, says nothing when unsure) |
| evidence for each kind of work, and the bar to win | `workshop/bench/crownGHM.py` (`status`, `missing`, `verdict`) |
| run arms until each has N runs, resumable | `workshop/bench/seriesGHM.py` |
| put a preset on a folder | `loadout/presets/presetGHM.py apply` (cannot take the old one's pieces off) |
| a preset in every folder at session start | `loadout/presets/everywhereGHM.py` |
| the hand-written table this would replace | root `README.md`, "Which preset for which situation" |

## Traps already paid for

1. **Runs counted in pieces.** Until 2026-12-25 `x22GHM.runs_of` cut runs started side by side into pieces and counted
   each as a cheap whole run: spark-long looked twice as cheap as keel ($0.074) and is dearer ($0.175). Any verdict made
   before then with `crownGHM`, `splitGHM` or `x22GHM` on side-by-side runs needs rerunning before it is quoted.
2. **The detector fails on Max's own words.** It covers 77% of its fresh test prompts, and 11 of 222 (5%) of the
   quotes of Max in the session cards: `python -B workshop/research/2026-12-25_job-switcher/count_jobs.py`. The quotes
   are often cut short, so the true figure may be higher; it is not known.
3. **Costs drift.** Bare's median on one unchanged exam was $0.273 on 2026-11-28 and $0.222 on 2026-12-12. Run the arms
   of a comparison in the same series, side by side. Never set new rows against another month's.
4. **A paid run cannot start in a cloud session.** The API refuses Max's key from there
   (`tournaments/open/2026-12-19_keel-models.txt`). Paid runs go on Max's PC with `--cap`. In the cloud the same command
   without `--cap` runs on Max's plan: only if they say so.
5. **One run is noise.** Six an arm at least (`crownGHM.MIN_UNITS`).
6. **An exam everyone passes ranks cost only; one everyone fails ranks nothing.** hard-cloud marks a run 0 or 1 whole,
   and mostly 0.
7. **Seconds taken while something else runs on the machine mean nothing.**
8. **A changed setup in mid-session may make the whole conversation be read again at full price.** Switch at a start.

## Stage 1: which jobs Max really does

A. In the cloud:
1. Set a third of the cards aside before reading any. Then `count_jobs.py --unsure` prints the quotes it could not place;
   label each by hand with one of the 12 jobs or `none`. Many are `none` rightly ("okay proceed", "Retry commits"): they
   carry on a job. What matters is the first message that names one, so score by session as well as by quote.
2. Add the rest to the router's `corpus/` as its README says, retrain, score with `bench_pick.py`.
3. Keep the new model only if wrong picks on the unseen third stay at or under 1% and it covers more than before.

B. On Max's PC (their real prompts are only there): count jobs over `~/.claude/projects` with the new model. Commit the
counts only, never a prompt.

**Done when** `JOBS.md` beside this file holds: jobs by share of sessions, coverage and wrong picks on the unseen third,
and the 3 or 4 commonest jobs, each matched to an exam above or marked NO EXAM.
**If coverage stays under 40%,** say so: a switcher would then mostly do nothing. Ask Max whether naming the job by hand
(`harness:<job>`, which exists) is enough.

## Stage 2: measure keel against its best rival

Ready: `workshop/bench/tournaments/open/2026-12-25_keel-by-job.txt` (recall, headroom, long-cloud; keel, lean-long, bare; 6
runs each). The three presets apply to an empty folder, and the headroom and long-cloud grades were proven on 2026-12-25.

1. Prove the grades again, free: `python -B workshop/bench/benchGHM.py --refs <the headroom and long-cloud sheets>`.
2. Tell Max the price and where it runs (trap 4), and wait for a yes. No yes, no run.
3. Run the file's `resume:` line until it prints DONE. It carries on after a restart. How to keep a cloud session alive
   meanwhile is at the top of `seriesGHM.py`.
4. hard-cloud is left out on purpose: it cannot rank (trap 6).

**Done when** its status says DONE, `PROOF.md` holds the dated verdict, the file is moved to `done/`, and the table above is
brought up to date.

## Stage 3: decide

For each of the commonest jobs, a rival beats keel only when, over 6 or more runs an arm from the same series, it is
right at least as often and costs at least 10% less, with the whole bootstrap range below 1.0x.

- No rival wins a common job: write **NO SWITCHER** with the numbers, close the plan, record it with `rejected.py`. This
  is a good result: one setup, nothing to maintain.
- One wins: write **BUILD** with the table job, preset, runs, saving.
- A common job is NO EXAM: say which one exam to write first. Do not guess its winner.

**Done when** `DECISION.md` beside this file holds one of those words and its evidence.

## Stage 4: build the switcher (only after BUILD)

1. One table file: job, preset, the evidence row. A job with no proven winner is not in it.
2. Extend `everywhereGHM.py` or the router; no new detector and no second preset tool.
3. A session's job is known from its first prompt, but its hooks and settings are loaded before that. First find out,
   with a live throwaway session, what can still change at that point. If the preset cannot, let the owner name the job
   at launch, or let the switch take hold at the next start. Write down which, with the proof.
4. Unsure, not in the table, or anything fails: keel, untouched.
5. Taking a preset off must remove its pieces, and leave alone a file the owner changed.
6. One line says which setup is on and why, and one command turns the switcher off.

**Done when** its selftest proves: each job in the table, unsure, a broken table, off, and a switch there and back that
leaves the folder byte for byte as it was. `verifyGHM.py` prints `VERIFY OK`.

## Stage 5: test it

Plain keel against keel with the switcher, same series, 6 or more runs an arm, on the jobs in the table and on one that is
not. It stays only if it is right as often and cheaper overall, and no dearer on the job that is not in the table.
Otherwise it is taken out and the reason recorded.

## Stage H: `route.hands`

Ready: `workshop/bench/tournaments/open/2026-12-25_keel-hands.txt`. Arms: `keel` and `keel-hands` (a draft preset). Work: the
sweep exam, new, one rename at 336 places in 30 files with 10 lookalikes to leave alone; and headroom, ordinary work, to see
what carrying it costs. Its grade is proven: it fails the untouched repo and passes the reference.

0. `keel` changes often: `keel-hands.json` must hold its pieces, env, settings and steps as they are that day, plus
   `route.hands`.
1. Max's yes, then one pair of runs on sweep. Read both transcripts: did `keel-hands` use `route_hands.py` at all? If not,
   the finding is that sessions do not reach for it. Mend that before buying more.
2. The rest of the file's runs.

Into keel if it is right as often, at least 10% cheaper on sweep and no dearer on headroom; otherwise it stays an extra.

## Before you stop

1. Set the stage's status here to `done <date>, <one-line result>`. A stage half done stays `open` with a line on what is left.
2. `python -B workshop/bench/verifyGHM.py` prints `VERIFY OK`.
3. Commit by path, push your own branch, open a draft pull request.
4. Tell Max in a few plain lines: the result, what was not proven, and the next stage. Offer the next session's card.

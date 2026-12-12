---
name: predict-then-run
description: Inward calibration of my own expectations - before running a selftest, a command, a data check or stating a claim, write down what I expect, my probability, and the expected seconds or count, then run it through the tool so the outcome grades me, with a Brier score and calibration table per kind, runtime bias, and a surprise-log of confident misses that suggests a scar-to-rule candidate when the same surprise repeats. Use this whenever I am about to run a check whose result I will report, before claiming "this will pass" or "this takes a minute", when a run surprises me, and before ending a long session (to read my score). Pairs with scar-to-rule, calibration-check, measure-first, vacuous-success-audit and numbers-pass.
---

# predict-then-run

This skill points inward. calibration-check grades market forecasts; this one grades MY forecasts about my own work.
I often say "this should pass", "about 20 s", "9/9" and then run the thing. Unless I wrote the guess down first, a
miss teaches nothing, because I remember the guess as right. The ledger keeps the guess before the run and lets the
run grade it. Confident misses become the surprise-log. A surprise that repeats becomes a rule candidate.

## The tool (ships with this skill)

`predict_run.py` (pure stdlib, `--selftest` 9/9, under 2 s):

```
python predict_run.py predict --kind selftest --label "skill-health on 3 new skills" --expect pass --p 0.9 --secs 30 --count 0 --tag skill-health
  -> 1016-031502-a3f1
python predict_run.py run 1016-031502-a3f1 --timeout 300 --count-regex "^FAIL" -- python -B skill_health.py --only a,b,c
python predict_run.py record <id> --outcome miss --note "WARN on description colon"     # for data/claim kinds
python predict_run.py score [--kind selftest]       # Brier, calibration buckets, runtime log2 bias, count accuracy
python predict_run.py surprises [--to-rule]         # newest confident misses first; repeats -> rule candidate
```

- The ledger is at `~/.claude/predictions.jsonl` by default (`--ledger` overrides it). It is append-only: a
  `predict` row, then `outcome` rows, and the newest outcome for an id wins. It starts empty and nothing real is
  seeded. The selftest uses a temp ledger.
- `--expect pass|fail` sets what `run` counts as a HIT: exit 0 for pass, non-zero for fail. Free text counts as
  pass. Use `record` for anything an exit code cannot judge.
- `run` executes the argument list after `--` with no shell and a timeout. A timeout or a failed start is a MISS.
- A surprise is p >= 0.8 and missed, or p <= 0.2 and hit. `--to-rule` groups surprises by kind, tag and direction.
  When a group has 2 or more, it prints a rule candidate for scar-to-rule.

## Uses and limits

- Use it on the checks I am about to report: selftests, skill_health, test suites, "the file has N rows". It costs
  one line before the run.
- Brier needs volume. Under about 20 resolved predictions per kind, read the surprise-log, not the score.
- The prediction must be written before the run, or the record is worthless. The tool cannot enforce that. Only the
  habit can.
- Runtime bias is the median of log2(actual/expected): +1 means runs take twice as long as I guess.

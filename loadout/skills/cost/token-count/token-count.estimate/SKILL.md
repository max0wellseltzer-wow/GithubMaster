---
name: token-count-estimate
description: Estimates token counts of files with no API call, refusing when the error is too big. Use when counting many files, when there is no API key, or a quick figure with an error bar is enough.
---

# Token count (estimate)

Estimates from a fit kept in `.claude/count-fit.json`. The fit is made from real counts of a few files. The
estimate refuses to answer when the fit's worst miss was over the error the owner accepts, so a bad fit is never
used quietly.

## Steps

1. Check a fit exists in the repo: `ls <repo>/.claude/count-fit.json`.
2. If it does not, make one. That needs real counts, which are API calls, and it writes the fit file. Ask the owner
   first, and use `token-count-exact` for the real counts if the owner prefers:
   ```bash
   python3 -B {{GHM}}/loadout/kits/find/index/index.count/count.py fit <file> [<file> ...] --model haiku
   ```
3. Estimate the files, with the error the owner accepts (3 percent is the default):
   ```bash
   python3 -S -B {{GHM}}/loadout/kits/find/index/index.count/count.py estimate <file> [<file> ...] --within 3
   ```
4. If it refuses, the fit is too rough for that error. Make a new fit with more files, or use the exact count.
5. Report the estimates, with the worst miss the fit had.

## Report

```
ESTIMATE: <file>: <tokens>, <file>: <tokens>
fit:      worst miss <percent> (limit <percent>), made <date>
refused:  none | <why>
```

## Rules

- No API call in this skill once the fit exists. Say that the figures are estimates.
- A refusal is a result. Do not lower the limit to get an answer.

## When

Estimate the token count of text files with no API call, from a kept fit that was checked against real counts, and refuse when the fit is not within the error the owner accepts. Use when counting many files, when no API key is set, or when a quick token figure with an error bar is enough.

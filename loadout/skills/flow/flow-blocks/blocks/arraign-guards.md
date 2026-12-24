---
name: arraign-guards
kind: check
does: Hand every guard hook the same bad acts and some innocent ones, in a throwaway clone.
out: TRIAL.json
skill: hook-preflight, block-no-verify-hook
run: works rule_trial arraign
cost: 0
---
The runner does this one: {dir}/TRIAL.json says what each guard refused, what only it refused, and any innocent it refused.

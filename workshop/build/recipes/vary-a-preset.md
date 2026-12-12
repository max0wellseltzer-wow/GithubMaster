# Recipe: make a variant of a preset that exists

**Use it:** an existing preset is close to what you need; you want to change one lever and know what it does.
**Why:** one change at a time is the only way a bench row means something. `lean-short` is `lean-long` with one
setting changed (`promptCacheTtl` 1h -> 5m), and its row says what that one setting is worth: -40% against bare,
ticket 17, 82 runs (README.md's preset table).

## Steps

1. See the one you start from: `python -B workshop/build/lookGHM.py what <old>`.
2. Copy it: `python -B workshop/build/makeGHM.py preset <new> "<what is different, and for when>" --from <old>`.
   It lands in `loadout/presets/experiments/drafts/`; its `measured` says "not measured".
3. Change ONE thing: a piece, a piece's arguments, one `env` limit, one `settings` value or one step.
4. Prove it is one change: `python -B workshop/build/lookGHM.py diff <old> <new>` must show only that.
5. Lint: `python -B workshop/build/makeGHM.py check-preset <new>`.
6. Bench both on the same sheet and model (recipe bench-arms.md). Write the numbers in `measured`.
7. It pays in its situation: `python -B workshop/build/makeGHM.py promote <new> "<situation>"`.

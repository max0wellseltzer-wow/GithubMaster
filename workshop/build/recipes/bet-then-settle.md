# Recipe: bet, then settle (changing a piece after a bench result)

**Use it:** a bench run showed a piece failing or costing too much, and you want to edit it.
**Why:** a prediction told after the result fits any result. A bet written BEFORE the edit is hashed; the next
bench run judges it. From Agentic Harness Engineering, mapped in `workshop/research/2026-11-28_ahe-hybrid/MAP.md`.

## Steps

1. Look: `python -B workshop/bench/evolveGHM.py diff <sheet> <arm>`, then `--why <question>`.
2. Bet BEFORE editing:
   `python -B workshop/bench/evolveGHM.py bet <sheet> <arm> --piece <kind/thing/variant> --level <level>
   --failed "<evidence>" --cause "<why>" --fix "<what the edit does>" --fixes q1,q2 --risks q3`
   A bet must name at least one question at risk.
3. Edit the piece. Its hash changes, so old rows are "before" and new rows "after".
4. Bench the same sheet, arm and model again (recipe bench-arms.md).
5. `python -B workshop/bench/evolveGHM.py settle`: EFFECTIVE, PARTLY, MIXED, HARMFUL or NO EFFECT.
6. `evolveGHM.py show` lists every bet and its verdict. Bets live in `workshop/bench/changes.txt` (by code only).

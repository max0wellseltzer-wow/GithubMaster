---
name: mutation-plants-run
description: Plants one bug at a time in a copy and requires the tests to go red. Use when asked 'do the tests really catch bugs', before trusting a green suite, or after a test change. Needs tests/plants.py.
---

# Mutation plants (run)

A green test suite proves little if it stays green over a bug. The plants file puts one planted bug at a
time into a copy of the code and checks that the tests fail. A plant the tests miss is a gap.

## Steps

1. Go to the repo root. Check `tests/plants.py` exists. If not, say so and stop: a plant list must be written
   first (`mutation-plants-grow`).
2. Run the plants, in an isolated mode, with no file in the repo changed:
   ```bash
   python3 -I -B tests/plants.py
   ```
3. Read each line:
   - `caught <name>`: the tests went red. Good.
   - `MISSED <name>`: the tests stayed green over that bug. A test is owed for it.
   - `NOT PLANTED <name>`: the text to replace is not in the code any more. The plant is stale; fix its text
     (do not delete the plant without the user's say-so).
4. The last line says `PLANTS PASS` or `PLANTS FAIL (n of m caught)`. Exit 1 means at least one was missed or not planted.
5. For each MISSED plant: write one test that would fail on that bug, run the plants again, and confirm it is caught.

No model is used. Cost: one test run per plant.

## Report

```
PLANTS:   <n caught> of <m>
MISSED:   <name> -> test owed: <what it should check>, or none
STALE:    <name> (text not found), or none
RESULT:   PLANTS PASS | PLANTS FAIL
```

## Rules

- Never edit the code to make a plant pass. The plant is the bug.
- A plant is only proof if its bug could really ship. Say what the bug is in plain words.

## When

Run a project's planted-bug check, which breaks one known thing at a time in a copy of the code and requires the tests to go red for each. Use when asked whether the tests really catch bugs, before trusting a green suite, or after a test change. Needs tests/plants.py in the repo.

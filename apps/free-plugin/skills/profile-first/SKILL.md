---
name: profile-first
description: "Finds where time goes before anyone parallelizes, caches or raises a timeout: names the cost terms, picks the dominant one, benchmarks with a declared baseline. Use when the user says 'this is slow', 'make it faster', 'speed up', 'it hangs', or pastes a slow script."
---

# Profile first

Speed work starts with a profile, not a pool. Real case (measured in GithubMaster's own test gate, 2026-12-04): the gate took 4m37s; a thread pool got it to 2m45s and hid the cause; a profile found one lookup walking a folder once per name, 307 times per import; walking once per process took it to 47 s. With this method an agent passed 24/24 assertions, without it 15/24.

## Steps
1. **Declare the benchmark before the candidate.** Time the code as it is on a fixed input; that number is the baseline. Take the minimum of N runs (N >= 3), not one run; the first run after a fresh start reads cold and lies.
2. **Profile.** For a Python script in the sandbox: `python3 scripts/hot.py -- script.py ARGS` (cProfile; prints top cumulative functions and REPEATS: functions called hundreds of times). Without a sandbox, ask the user to run `python -m cProfile -s cumtime script.py | head -30` and paste it.
3. **Decompose into named terms** (reading files, parsing, one lookup repeated, network wait, startup/import, real compute) and name the dominant one with its share. Do not touch the others.
4. **Read REPEATS first.** A walk, read or subprocess called hundreds of times usually means a lookup that should be computed once and kept.
5. **Fix the dominant term only**, keeping behaviour exact. A cache must re-check on a miss or a moved file.
6. **Prove the answers are identical**: compare the output before and after (same bytes or same checksum), then time again, min of N, against the declared baseline.
7. Only now consider parallelism or a longer timeout.

## Not a profile problem
A real hang (waiting for input, a lock, a network call) shows as one call holding all the time and no CPU. Look at what it waits on, not at the profile.

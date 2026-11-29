---
name: dark-frame
description: Astronomy-style timing hygiene - before believing a speedup, time an EMPTY call with the same argument shape (the dark frame) interleaved with the candidates, subtract its median, and report per function the raw time, the signal above the dark, the dark's jitter as the noise floor, the SNR and BELOW NOISE FLOOR when the code is too fast to time that way; a pair comparison gives the raw ratio and the dark-corrected ratio and says A FASTER, B FASTER or NO DIFFERENCE against the standard error of the medians. Use this whenever a speed claim compares fast functions (microseconds or less), when a benchmark ratio looks too small or too large, before writing "N times faster" in a commit or receipt, or when Max asks whether a measured speedup is real. Pairs with speed-proof, measure-first, fast-path-proof and numbers-pass.
---
# dark-frame

## Pitch [IMAGINED]
An astronomer takes a dark frame - an exposure with the shutter closed - and subtracts it from every image, because
the sensor glows on its own. A benchmark glows too: the timer, the loop and the call itself cost time even when the
code under test does nothing.

## Mechanism [REAL]
Rounds interleave the dark frame and every candidate (number calls per sample, repeat samples), so CPU drift and
turbo affect all alike. Signal = median(raw) - median(dark); floor = 1.4826 * MAD of the dark samples; a function is
BELOW NOISE FLOOR when signal < 3 floor. Comparisons use the standard error of each median (1.2533 * robust sd /
sqrt(n)), so a loaded machine widens the band instead of inventing a difference. Corrected ratio = signal_A / signal_B.

## Procedure
1. Name the functions and the argument: `python dark_frame.py mod.py:old mod.py:new --arg 1000`.
2. If either is BELOW NOISE FLOOR, raise --number (more calls per sample) until it is not; do not quote its ratio.
3. Quote the dark-corrected ratio, not the raw one, and only with a FASTER verdict; then hand the claim to speed-proof
   for the same-answers proof.

## Usage
```
python dark_frame.py gt_wrap.py:gt30 gt_wrap.py:ge30 --arg 30.5 --number 2000 --repeat 21
dark frame (empty call): 370.5 ns, noise 52.9 ns
gt30 / ge30: raw ratio 1.088, dark-corrected ratio 1.256 -> NO DIFFERENCE
python dark_frame.py --selftest          # 7 PASS lines
```
Exit: 0 a difference above noise, 1 below noise or no difference, 2 bad input.

## Evidence
Real run 2026-10-16 on tv-screener's `prims.gt` vs `prims.ge` at 30.5 (read-only wrapper): the empty call costs 370 ns
of the 563-613 ns raw times, so the raw ratio 1.09 becomes 1.26 after subtraction - and still NO DIFFERENCE under this
machine's load. The first selftest used the target's own spread as the floor and called a 440 us loop "below noise"
on the loaded PC (MAD 40%); the floor is now the dark's jitter and comparisons use the median's standard error.
Planted 3, caught 2 on the first round (disabling the NO DIFFERENCE test survived: the only equal pair sat below the floor); an above-floor equal pair was added and the rerun caught 3 of 3.

## Provenance
skill-foundry dry run 2026-10-16: "dark-frame: PASSES ALL GATES" (finder top hit signal-nulls norm 0.25; metaphor
BUILD - speed-proof's harness takes min of N but subtracts no empty-call overhead).

Pairs with speed-proof (same answers, faster, with proof), measure-first, fast-path-proof, numbers-pass.

---
name: sonify
description: Maps a series to pentatonic pitches and writes a mono 16-bit WAV file to hear the data, reporting the pitch range and the loudest jumps. Use this whenever Max wants to hear a price or equity series instead of looking at it. Pairs with ascii-sketch, fft-spectrum, texture-view and pov-core.
---

# sonify

A SENSE lens of the point-of-view family (engine: pov-core). The ear catches rhythm, repetition and sudden leaps that the eye smooths over. This lens maps each bar's value onto 15 notes of C-major pentatonic over three octaves (no wrong notes, so only the contour is heard) and its move size onto loudness, so a crash is a loud downward leap. It writes a WAV file and reports the melody, the pitch range and the biggest leaps.

## The tool (ships with this skill)

```
python sonify.py --selftest
python sonify.py <series file> [--opt out=<file.wav>] [--opt tone_ms=120] [--opt max_bars=2000] [--json]
```
```python
from sonify import apply
apply("close.csv", out="close.wav")["stats"]["seconds"]
```
Example: `leap at bar 8: G5 -> D4 (-6 steps, loudness 0.85)`

## Uses and limits

- Without `out` the WAV goes to the system temp folder under a name hashed from the data.
- Min-max scaling means one extreme outlier squeezes everything else into a few notes. Log or clip the series first if that happens.
- Series longer than max_bars are thinned by stride, which drops detail. Paper-only: hearing a pattern is not evidence of an edge.

---
name: matched-filter
description: Find a KNOWN template pattern buried in noise - slide it along the signal, measure normalized correlation at each offset, and return the best-matching location, its score, and whether it clears a detection threshold. Use this whenever Max wants to detect a known shape/motif/pattern in a noisy stream, locate where a template occurs, align two signals, or asks "is this pattern in here, and where?". Pairs with resonance and immune-memory.
---

# matched-filter

The matched filter is the provably optimal detector of a KNOWN signal shape in noise - how radar finds an echo, how gravitational-wave detectors pull a chirp out of a roar, how a scanner locks onto a barcode. You slide the template along the signal, measure normalized correlation at each offset, and the peak tells you where the pattern is and how strongly it's present. Because the correlation is normalized, a strict threshold cleanly separates a real match from noise.

## The tool (ships with this skill)

`matched_filter.py` - pure stdlib, deterministic, selftest 6/6:

```
from matched_filter import detect, correlate_at
detect(signal, template, threshold=0.8)   # -> {lag, score, detected}
python matched_filter.py --selftest        # embedded template scores 0.997; pure noise peaks ~0.82
```

- Returns the best lag and its Pearson correlation (−1..1); `detected` is True when the score clears `threshold`. An exact match scores ~1, an inverted copy ~−1.

## Uses and calibration

Detecting a known waveform/motif/sequence in a stream, locating where it occurs, aligning two series. Choose the threshold from the noise floor: in the selftest, an embedded template scored 0.997 while the noisiest spurious peak reached 0.82, so a threshold of ~0.9 cleanly separates them - measure your own noise ceiling and set it above. Use `matched-filter` when you know the template shape; use `resonance` when you're looking for an unknown repeating PERIOD, and `immune-memory` to flag novelty against a learned normal.

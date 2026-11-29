---
name: fft-spectrum
description: Decompose a signal into its frequencies with a fast Fourier transform - the full power spectrum and the dominant cycles with their periods - plus an inverse transform and a short-time spectrogram (dominant period per sliding window, so a cycle that drifts over time is tracked). Use this whenever Max wants to know every cycle in a series (not just one), find periodic components, filter by frequency, check a signal's spectral content, or asks "what frequencies/cycles are in this?" or "is this cycle lengthening/shortening?". Pairs with resonance (one dominant period) and moire (beats between two cycles).
---

# fft-spectrum

Any series can be written as a sum of sine waves, and the FFT finds how strong each one is in O(n log n). `resonance` finds the single dominant repeat period. The spectrum shows all the cycles at once, so a two-cycle signal shows two peaks instead of a confusing blend.

## The tool (ships with this skill)

`spectrum.py` - radix-2 Cooley-Tukey, pure stdlib (cmath), selftest 7/7:

```
from spectrum import fft, ifft, power_spectrum, dominant_frequencies
dominant_frequencies(series, top=3)   # -> [{freq (cycles/sample), period (samples), power}, ...]
power_spectrum(series)                # one-sided (freq, power), mean removed
python spectrum.py --selftest
```

- The input is zero-padded to a power of two. Each frequency is in cycles per sample, so the period is 1/frequency in samples.
- The selftest checks the FFT against a brute-force DFT, checks that the inverse recovers the signal, checks that energy is preserved (Parseval), and checks that it finds both tones in a two-tone signal.

## Notes

Remove a strong trend first (difference the series or detrend it), or its energy spreads across low frequencies. Padding makes the frequency bins finer, but it does not add information. Use `resonance` to quickly confirm one period, and this to see the full mix.

## Spectrogram (merged from spectrogram)

Astronomers read a galaxy's redshift as the stretch of known spectral lines; the cosmological version is a wavelength that lengthens over time. The trading analogue is a cycle whose period drifts. One FFT over the whole series smears a drifting cycle into a broad hump. The short-time Fourier transform (Gabor 1946) slides a tapered window along the series and takes one FFT per window, so you get the dominant period as a function of time.

```
from spectrum import spectrogram
spectrogram(series, window=256, step=128)   # -> [{start, center, freq, period, power}] per window
```

- Each window is mean-removed, Hann-tapered, zero-padded to 4x the next power of two, and its peak is refined by parabolic interpolation on log power. Reusing the same `fft` keeps one implementation.
- Selftest: a chirp whose period lengthens linearly from 10 to 40 samples over 2048 points is tracked in all 15 windows. The periods rise monotonically, and every window lands within 10% of the true period at its centre (observed error under 1%).
- Limits: time and frequency resolution trade off (Gabor's uncertainty). A window must hold several cycles (at least ~4) of the period you care about, and a short window blurs the period. Only the single strongest peak per window is reported. Run `dominant_frequencies` on a window when two cycles compete. On market data, test any apparent drift against shuffled or phase-randomised nulls (signal-nulls) before you believe it.

---
name: refraction
description: Compute how a ray bends crossing a boundary between two media (Snell's law), the critical angle, and when total internal reflection traps it so it cannot cross at all. Use this whenever Max needs the optics of a boundary - refraction angle, critical angle, total internal reflection (fiber optics, lenses, prisms, acoustics, any wave crossing a speed boundary) - or wants an exact model of "a signal that can't escape past a critical threshold". Pairs with union-find (percolate) and the general boundary-crossing idea.
---

# refraction

A wave changes speed crossing between media and bends by Snell's law; going from a slow medium into a fast one past a critical angle it cannot escape at all and reflects entirely back - total internal reflection, the effect that keeps light bouncing down a fiber-optic cable for miles. This gives you the exact refracted angle, the critical angle, and TIR detection - precise optics in a few lines.

## The tool (ships with this skill)

`refraction.py` - pure stdlib (exact optics), deterministic, selftest 6/6:

```
from refraction import snell, critical_angle
snell(30, n1=1.0, n2=1.5)     # -> {refracted, total_internal_reflection, angle} (bends toward normal: ~19.47)
critical_angle(1.5, 1.0)      # -> ~41.81 deg (glass -> air); None going into a denser medium
python refraction.py --selftest
```

- `n1`, `n2` are refractive indices (ratios of wave speed); a ray entering a denser medium bends toward the normal, and one leaving a dense medium past the critical angle undergoes total internal reflection.

## Beyond optics

It is exact for any wave crossing a speed boundary - light, sound, seismic - so reach for it whenever you need real refraction math. It also serves as a clean model of a thresholded boundary crossing: below the critical angle a signal passes through (bent); beyond it, the signal is wholly trapped on its side. For the related idea of connectivity suddenly appearing at a threshold, see `union-find` (`percolate`).

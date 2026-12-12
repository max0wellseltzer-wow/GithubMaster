---
name: parallax
description: Triangulate a hidden position and distance from two observations taken a known distance apart, where a nearer target shows a larger angular shift (more parallax). Use this whenever Max wants to estimate a position/distance/depth from two offset viewpoints, infer an unobservable value by triangulating two measurements, do stereo/sensor fusion, or asks "how far / where is it, given these two angles?". Pairs with refraction and matched-filter.
---

# parallax

Blink each eye and a near finger jumps against the background while a far one barely moves - the size of that jump encodes distance. Two viewpoints a known baseline apart, each with a bearing to the same target, pin down where the target is, and the nearer it sits the larger the angular difference (the parallax). It's how astronomers measure star distances and how stereo vision gauges depth - and more generally, how you recover a hidden value from two offset observations.

## The tool (ships with this skill)

`parallax.py` - pure stdlib (exact trig), deterministic, selftest 6/6:

```
from parallax import triangulate
triangulate(baseline, angle_left_deg, angle_right_deg)
# -> {resolved, target: (x, y), distance, parallax_angle}
python parallax.py --selftest   # recovers a known target; a near target shows ~23 deg parallax vs ~1.9 for the far one
```

- Two observers on the x-axis (at 0 and `baseline`), each reporting a bearing to the target; it solves the ray intersection. Equal bearings (parallel rays) can't be resolved - the target is effectively at infinity.

## Uses

Estimating depth/distance from two cameras or sensors, inferring an unobservable quantity by triangulating two offset measurements, fusing two vantage points. The precision degrades with distance (a far target gives a tiny parallax angle, so small angle errors blow up the distance) - a wider baseline buys back precision. For the physics of a ray bending across a boundary use `refraction`; to detect a known pattern in a signal, `matched-filter`.

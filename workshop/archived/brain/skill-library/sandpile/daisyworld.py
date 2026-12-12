"""sandpile - Watson & Lovelock's Daisyworld and a generic N-type version (backs the sandpile skill).

Seed: planetary homeostasis x selection. Watson & Lovelock 1983 ("Biological homeostasis of the global
environment: the parable of Daisyworld", Tellus B 35): black daisies (albedo 0.25) warm their surroundings,
white daisies (0.75) cool them, bare ground is 0.5. Each grows best at 22.5 C. Nobody aims at a planetary
temperature, yet selection on local growth holds it near the optimum over a wide range of solar luminosity.

Equations (from memory - verify against Watson & Lovelock 1983, eqs. 1-7):
    x = p - A_w - A_b                                  bare fertile ground (p = 1)
    dA_i/dt = A_i (x beta(T_i) - gamma),  gamma = 0.3  (death rate)
    beta(T) = max(0, 1 - 0.003265 (22.5 - T)^2)        growth, zero outside ~5..40 C
    A_p = x a_g + A_w a_w + A_b a_b                    planetary albedo
    sigma (T_e + 273)^4 = S L (1 - A_p),  S = 917 W/m2, sigma = 5.67e-8
    (T_i + 273)^4 = q (A_p - a_i) + (T_e + 273)^4,  q = 2.06e9 K^4   (q from memory - verify; it must be
                                                        below S L / sigma or local heat transport is reversed)
Daisy cover is floored at 0.01 (a seed bank), as in the usual implementations.

Generic version (rein control - McDonald-Gibson, Dyke, Di Paolo & Harvey 2008, J. Theor. Biol. 251, "Environmental
regulation can arise under minimal assumptions"; from memory - verify): N agent types, type i pushes a shared
variable E by effect e_i per unit cover and grows by beta_i(E) = max(0, 1 - ((E - pref_i)/width)^2);
E = forcing + sum_i e_i A_i. A type regulates on the side of its preference where its push makes its own
growth fall - negative feedback without any agent aiming at E.

    from sandpile import Params, sweep, regulation_range, generic_sweep
    up, down = sweep(Params(), lum=[0.5 + 0.01 * k for k in range(121)])
    regulation_range(up, band=(12.5, 32.5))
    python sandpile.py --selftest
"""
from __future__ import annotations

import math
import random
import sys
from dataclasses import dataclass

SIGMA_SB = 5.67e-8


@dataclass(frozen=True)
class Params:
    albedo_white: float = 0.75
    albedo_black: float = 0.25
    albedo_ground: float = 0.5
    solar: float = 917.0
    q: float = 2.06e9
    gamma: float = 0.3
    t_opt: float = 22.5
    k_growth: float = 0.003265
    seed_cover: float = 0.01
    dt: float = 0.05
    steps: int = 800

    def validate(self):
        for name in ("albedo_white", "albedo_black", "albedo_ground"):
            if not 0.0 <= getattr(self, name) <= 1.0:
                raise ValueError(f"{name} must be in [0, 1]")
        if not self.albedo_black < self.albedo_ground < self.albedo_white:
            raise ValueError("need albedo_black < albedo_ground < albedo_white")
        if self.solar <= 0 or self.q < 0 or self.gamma <= 0 or self.k_growth <= 0 or self.dt <= 0:
            raise ValueError("solar, gamma, k_growth, dt must be > 0 and q >= 0")


def _beta(T, p: Params):
    return max(0.0, 1.0 - p.k_growth * (p.t_opt - T) ** 2)


def temperatures(aw, ab, L, p: Params, life=True):
    x = 1.0 - aw - ab
    ap = x * p.albedo_ground + aw * p.albedo_white + ab * p.albedo_black if life else p.albedo_ground
    te4 = p.solar * L * (1.0 - ap) / SIGMA_SB
    if life and p.q >= p.solar * L / SIGMA_SB:
        raise ValueError("q must be below S*L/sigma (local temperatures would be inverted)")
    tw = (max(0.0, p.q * (ap - p.albedo_white) + te4)) ** 0.25 - 273.0
    tb = (max(0.0, p.q * (ap - p.albedo_black) + te4)) ** 0.25 - 273.0
    return te4 ** 0.25 - 273.0, tw, tb


def steady(L, p: Params, aw=0.01, ab=0.01) -> dict:
    """Integrate to (near) steady state at luminosity L from the given cover."""
    for _ in range(p.steps):
        x = 1.0 - aw - ab
        _, tw, tb = temperatures(aw, ab, L, p)
        aw = max(p.seed_cover, aw + p.dt * aw * (x * _beta(tw, p) - p.gamma))
        ab = max(p.seed_cover, ab + p.dt * ab * (x * _beta(tb, p) - p.gamma))
    te, tw, tb = temperatures(aw, ab, L, p)
    return {"L": L, "white": aw, "black": ab, "T": te, "T_white": tw, "T_black": tb,
            "T_dead": temperatures(0, 0, L, p, life=False)[0]}


def sweep(p: Params = Params(), lum=None):
    """Luminosity up then down, carrying the daisy cover between steps (shows hysteresis)."""
    p.validate()
    lum = list(lum or [0.5 + 0.01 * k for k in range(121)])
    up, aw, ab = [], p.seed_cover, p.seed_cover
    for L in lum:
        s = steady(L, p, aw, ab)
        aw, ab = s["white"], s["black"]
        up.append(s)
    down = []
    for L in reversed(lum):
        s = steady(L, p, aw, ab)
        aw, ab = s["white"], s["black"]
        down.append(s)
    return up, down[::-1]


def regulation_range(rows, band=(12.5, 32.5), key="T", xkey="L") -> dict:
    """Widest contiguous run of rows whose `key` lies inside `band`, as (x_lo, x_hi, width)."""
    best, cur = None, None
    for r in rows:
        if band[0] <= r[key] <= band[1]:
            cur = (cur[0], r[xkey]) if cur else (r[xkey], r[xkey])
            if best is None or cur[1] - cur[0] > best[1] - best[0]:
                best = cur
        else:
            cur = None
    if best is None:
        return {"lo": None, "hi": None, "width": 0.0}
    return {"lo": best[0], "hi": best[1], "width": best[1] - best[0]}


# ------------------------------------------------------------------ generic rein-control version
def generic_steady(forcing, types, width=10.0, gamma=0.3, seed_cover=0.001, dt=0.05, steps=1500, cover=None):
    """types: [(effect, pref), ...]. Returns E and covers at steady state for a given external forcing."""
    a = list(cover or [seed_cover] * len(types))
    for _ in range(steps):
        E = forcing + sum(e * ai for (e, _), ai in zip(types, a))
        x = 1.0 - sum(a)
        a = [max(seed_cover, ai + dt * ai * (x * max(0.0, 1.0 - ((E - pref) / width) ** 2) - gamma))
             for (e, pref), ai in zip(types, a)]
    E = forcing + sum(e * ai for (e, _), ai in zip(types, a))
    return {"F": forcing, "E": E, "cover": a}


def generic_sweep(types, forcings, **kw):
    if not types or any(len(t) != 2 for t in types):
        raise ValueError("types must be a non-empty list of (effect, pref)")
    rows, cover = [], None
    for F in forcings:
        r = generic_steady(F, types, cover=cover, **kw)
        cover = r["cover"]
        r["E_dead"] = F
        rows.append(r)
    return rows


def _selftest() -> bool:
    ok = {}
    rng = random.Random("sandpile/selftest")
    p = Params()
    lum = [0.5 + 0.01 * k for k in range(121)]
    up, down = sweep(p, lum)
    band = (p.t_opt - 10.0, p.t_opt + 10.0)
    life = regulation_range(up, band)
    dead = regulation_range(up, band, key="T_dead")
    life_dn = regulation_range(down, band)
    print(f"  T within {band[0]}..{band[1]} C: with daisies L {life['lo']:.2f}..{life['hi']:.2f} "
          f"(width {life['width']:.2f}); bare planet L {dead['lo']:.2f}..{dead['hi']:.2f} (width {dead['width']:.2f});"
          f" downward sweep width {life_dn['width']:.2f}")
    ok["regulation range with life is >= 2x the lifeless range"] = life["width"] >= 2.0 * dead["width"]
    inside = [r["T"] for r in up if life["lo"] <= r["L"] <= life["hi"]]
    mean_t = sum(inside) / len(inside)
    print(f"  mean planetary T inside the regulated range: {mean_t:.2f} C (bare planet over the same L: "
          f"{min(r['T_dead'] for r in up if life['lo'] <= r['L'] <= life['hi']):.1f}.."
          f"{max(r['T_dead'] for r in up if life['lo'] <= r['L'] <= life['hi']):.1f} C)")
    ok["temperature stays near 22.5 C inside the range (mean within 5 C)"] = abs(mean_t - p.t_opt) < 5.0
    at = lambda L: min(up, key=lambda r: abs(r["L"] - L))
    ok["mechanism: black daisies dominate when dim, white when bright; bare planet matches the closed form"] = (
        at(0.75)["black"] > at(0.75)["white"] and at(1.3)["white"] > at(1.3)["black"]
        and abs(at(1.0)["T_dead"] - ((p.solar * 0.5 / SIGMA_SB) ** 0.25 - 273.0)) < 1e-9)
    types = [(+25.0, 20.0), (-25.0, 25.0)]                   # one pushes E up, one pushes it down
    g = generic_sweep(types, [2.0 * k for k in range(-2, 26)])
    gl = regulation_range(g, band=(17.5, 27.5), key="E", xkey="F")
    gd = regulation_range(g, band=(17.5, 27.5), key="E_dead", xkey="F")
    print(f"  generic 2-type rein control: E within 17.5..27.5 for forcing {gl['lo']:.0f}..{gl['hi']:.0f} "
          f"(width {gl['width']:.0f}; no agents: width {gd['width']:.0f})")
    ok["generic N-type version: agents widen the regulated forcing range >= 2x"] = gl["width"] >= 2.0 * gd["width"]
    pick = sorted(rng.sample(lum, 12))
    ok["sweeps are deterministic (same random luminosity grid, same path)"] = sweep(p, pick) == sweep(p, pick)
    try:
        sweep(Params(albedo_white=1.3), lum[:3])
        ok["planted bad parameter (white albedo 1.3) is rejected"] = False
    except ValueError:
        ok["planted bad parameter (white albedo 1.3) is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv[0] == "sweep":
        up, down = sweep(Params())
        print("    L   T_up  T_down  T_dead  white  black")
        for u, d in zip(up[::5], down[::5]):
            print(f"{u['L']:5.2f} {u['T']:6.1f} {d['T']:7.1f} {u['T_dead']:7.1f} {u['white']:6.2f} {u['black']:6.2f}")
        return 0
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

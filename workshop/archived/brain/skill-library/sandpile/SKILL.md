---
name: sandpile
description: Model self-organized criticality - add one grain at a time and watch avalanches of unpredictable size emerge, with the system tuning ITSELF to the critical state. Use this whenever Max wants to model cascading failures where a tiny input causes an outsized collapse, stress-test how a loaded system sheds, explore avalanche/blackout/crash dynamics, or asks "why does one small thing sometimes bring the whole thing down?". Also (formerly daisyworld) - "Run Watson and Lovelock's 1983 Daisyworld (black and white daisies, albedo-driven local temperatures, growth peaked at 22.5 C) as a luminosity sweep up and down". Also (formerly murmuration) - "how do these agree without a coordinator?"; "Reach decentralized consensus by local alignment". Pairs with cascade and supersaturation.
---

# sandpile

Drop sand one grain at a time and the pile organizes itself to a critical state: the next single grain might do nothing, or trigger an avalanche of any size - with no special trigger and no tuning. That self-organized criticality is the shape of forest fires, earthquakes, traffic jams, and market crashes: the system sits perpetually on the edge, and a small input occasionally causes an enormous, unpredictable cascade. The sandpile is the canonical model.

## The tool (ships with this skill)

`sandpile.py` - pure stdlib (1-D Abelian sandpile), deterministic, selftest 6/6:

```
from sandpile import SandPile
p = SandPile(n, threshold=2)
p.add(i)        # -> avalanche size (number of topples triggered); the pile always relaxes to stable
python sandpile.py --selftest   # most adds are quiet; some trigger multi-topple avalanches (seen up to 16)
```

- A site topples at `threshold`, shedding one grain to each neighbor (edges lose grains); the add returns the avalanche size. Most adds are quiet; occasionally one cascades.

## Uses

Modeling cascading failure in a loaded system (where one more unit of stress sheds across neighbors), reasoning about why small inputs sometimes cause outsized collapses, generating avalanche-size statistics for a criticality study. `sandpile` is self-organized criticality (the system finds the edge on its own); `cascade` is contagion on a network with explicit per-node thresholds; `supersaturation` is a single quantity primed past a threshold awaiting a trigger. All three are "small cause, big effect" from different angles.

## daisyworld self-regulation model and its steady states (merged from daisyworld)

Seed: **planetary homeostasis x selection**. Watson & Lovelock 1983 ("Biological homeostasis of the global environment: the parable of Daisyworld", *Tellus B* 35) built a planet with only black daisies (albedo 0.25), white daisies (0.75) and bare ground (0.5). Each daisy grows by β = max(0, 1 - 0.003265(22.5 - T)²) at its *local* temperature and dies at γ = 0.3. Local temperature comes from (T_i+273)⁴ = q(A_p - A_i) + (T_e+273)⁴, and planetary temperature from σ(T_e+273)⁴ = S·L(1 - A_p) with S = 917 W/m². Black daisies run warm and win on a dim planet, warming it. White daisies run cool and win on a bright one, cooling it. No daisy aims at a planetary temperature, yet selection holds it near 22.5 C across a wide range of luminosity, then the system collapses abruptly with hysteresis. The tool uses **q = 2.06×10⁹ K⁴ (from memory - verify against Watson & Lovelock 1983)**. The other equations are also written from memory and marked that way in the source.

The generic version is rein control (McDonald-Gibson, Dyke, Di Paolo & Harvey 2008, *J. Theor. Biol.* 251; from memory - verify). Type i pushes a shared E by e_i per unit cover and grows by max(0, 1 - ((E - pref_i)/width)²). A type regulates on the side of its preference where its own push lowers its own growth, which gives negative feedback with no setpoint anywhere in the code.

### The tool (ships with this skill)

`daisyworld.py` - pure stdlib, deterministic, selftest 6/6 (about 4 s):

```
from daisyworld import Params, sweep, regulation_range, generic_sweep
up, down = sweep(Params(), lum=[0.5 + 0.01 * k for k in range(121)])   # carries cover: hysteresis visible
regulation_range(up, band=(12.5, 32.5))                 # with life, key "T"
regulation_range(up, band=(12.5, 32.5), key="T_dead")   # lifeless baseline
generic_sweep([(+25, 20), (-25, 25)], forcings=range(-4, 52, 2))   # rows with F, E, E_dead, cover
python daisyworld.py sweep      # table of T_up, T_down, T_dead, white, black
```

- Selftest results. With daisies, T stays within 22.5 ± 10 C for L 0.72 to 1.54 (width 0.82), against 0.83 to 1.07 (width 0.24) for the bare planet. The mean T inside that range is 22.49 C, while the bare planet runs from 3.2 to 61.1 C over the same L. Generic rein control with one pusher up and one down holds E inside 17.5 to 27.5 for forcing 12 to 44 (width 32, against 8 with no agents).
- The downward sweep shows hysteresis. Life persists to lower L than where it first takes hold, and once the daisies die at high L they only return when L falls well back.
- `Params.validate` rejects albedos outside [0, 1] or out of order. A q at or above S·L/σ is also rejected, because local temperatures would invert.

### Uses and limits

Use it to judge whether a set of opposing agents or rules regulates a shared quantity, and over what range. Examples are a mean-reversion book against momentum books holding net exposure, or throttles pushing load each way. Read off the regulated range and where it breaks. The lesson is that regulation needs agents whose *own* growth falls as they push the shared variable further, and that it fails abruptly at the edges. Daisyworld is a parable, and its numbers are model units. The generic version uses a global E with no local differences, so the types need different preferences: two identical types with opposite pushes cancel out and regulate nothing. The tool demonstrates a mechanism and is not a calibrated model of any market.

## leaderless alignment (flocking) model and its order parameter (merged from murmuration)

A starling murmuration wheels as one with no leader - each bird simply aligns to its near neighbors, and global coordination emerges from that purely local rule. The same mechanism is decentralized consensus: agents that only ever average their neighbors' state provably converge to agreement on a connected network, no central coordinator needed. The order parameter measures how far along they are (0 = every-which-way, 1 = all aligned).

### The tool (ships with this skill)

`murmuration.py` - pure stdlib, deterministic, selftest 6/6:

```
from murmuration import flock, order_parameter, align_step
order_parameter(headings)                    # 0 (disordered) .. 1 (consensus)
flock(headings, neighbors, rate=0.5, steps=60)   # run local alignment to consensus
python murmuration.py --selftest   # random headings -> order 0.10 climbs to 1.00 by local averaging alone
```

- `neighbors(i)` returns agent i's neighbor indices (the coupling graph); each step turns each agent toward its neighbors' average heading by `rate`.

### Uses and the condition for consensus

Leaderless agreement across a network, synchronizing clocks/estimates by local gossip, smoothing a field of directions, decentralized averaging. It reaches consensus only when the neighbor graph is CONNECTED (an isolated agent or a disconnected cluster keeps its own heading - the selftest checks that an agent with no neighbors is left alone). `murmuration` is continuous local-averaging consensus; `quorum-sense` is a threshold vote (act once enough agree); `diffuse-rank` spreads importance rather than aligning state.

---
name: inflate
description: Expands each because or therefore step of a text into its reason, its conclusion, the unstated bridging premise and the conclusion terms the reason never grounds. Use this whenever Max meets an argument that feels too quick and wants its hidden premises written out. Pairs with smuggled-premise, child-why-chain, mirror-image and pov-core.
---

# inflate

A **scale** lens that zooms in on each step of an argument. It is the opposite of squash. Each inference marker (because, since, so, therefore, hence, which means, if-then, or a sentence that opens with Therefore) is blown up into four parts: the reason, the conclusion, the bridge premise the step needs but never states ("whenever <reason>, <conclusion>"), and the conclusion's content words that never appear in the reason. Every ungrounded word is a jump that the hidden bridge has to carry.

## The tool (ships with this skill)

`inflate.py`: pure stdlib on top of pov-core. Selftest 6/6.

```
python inflate.py <file|text> [--json]
python inflate.py --selftest
from inflate import apply; apply("The fund lost money in March. Therefore the manager is incompetent.")
```

Example (pov-core probe text):

```
[inflate] (text) 2 inference steps inflated; widest leap 'We will obviously launch the new screener next week' needs 6 terms the reason never grounds
  - [conditional] 'we stop' <= 'the nightly job fails again'; unstated bridge: whenever the nightly job fails again, we stop; ungrounded terms: stop
```

## Uses and limits

- Markers are matched with regexes, and only the first marker in a sentence is used. Implicit inferences with no marker are not seen; read-as-spec or smuggled-premise can catch those.
- The bridge premise is written mechanically. It shows what must be true for the step to hold, not whether it is true.
- "so" as an intensifier ("so fast") can give a false step.

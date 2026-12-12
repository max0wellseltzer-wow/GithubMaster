---
name: packet-commons-rule-census
description: Use this whenever a reactivation packet steers a rating wave, to list who is in, who sets the rules, who checks ratings, and what happens when a rule breaks, before the wave runs.
---

# packet-commons-rule-census

1. Run `grep -n -i -E 'rat|edit|wave|rule|never|must' mindpack/packets/fable-tvscreener-001.md` to list lines naming raters, editors, waves, rules, and prohibitions.
2. Run `head -n 3 mindpack/packets/fable-tvscreener-001.md` and `tail -n 2 mindpack/packets/fable-tvscreener-001.md` to see who sets the frame and how it closes.
3. Report whether the packet states 20 ratings per wave. If it does not, print that the count is missing rather than assuming it.
4. For each rule found, state the response the packet names when it is broken. A rule with no named response is reported as unsanctioned.

Born from: register. Lens: Ostrom. Parents: front-matter-rule-census, gates-beat-steering-check.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.

---
name: plain-algorithm
description: "Reduces a metaphor-named idea to the plain algorithm it is, so the name stops doing the work. Use when the user shares an idea, feature or method with a poetic or borrowed name (ant colony, immune system, tide, gardening, chemotaxis, 'organic') and asks 'what is this really', 'explain without the metaphor', 'what would this be in code', or 'is this actually new'."
---

# Plain algorithm

A metaphor can feel like an explanation without being one. Strip the name and see what is left.

## Steps

1. Write the idea as: name, then one sentence of what it does in its own words.
2. Replace every metaphor word with the thing it stands for. Output: input, state kept, the repeated step, the stop rule.
3. Name the standard algorithm or pattern it matches, if any (for example "move toward the strongest signal" is gradient ascent / greedy hill-climbing; "pool of reusable items" is a buffer pool or cache). If none fits, say "no standard match".
4. Verdict, with one reason: it IS a known thing (use that name and its known limits), it ADDS something (state exactly what), or it ADDS NOTHING (the metaphor was only decoration).
5. Stress-test the analogy: list which source part maps to which target part, and one place it breaks. A prediction that relies on a part with no mapping ("reversals follow the moon") comes from the metaphor, not the mechanism; drop it.

## Output format

`Name -> plain: <input> -> <step repeated> -> <stop>. Matches: <algorithm or none>. Verdict: <IS / ADDS / ADDS NOTHING> - <reason>.`

Limit: matching is by your knowledge of standard algorithms; say [GUESS] when the match is loose.

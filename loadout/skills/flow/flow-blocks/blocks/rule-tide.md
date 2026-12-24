---
name: rule-tide
kind: think
does: Decide for each pair which side crosses, and merge the forked ones by hand.
in: TWINS.json
out: RULING.json
skill: merge-queue
gate: works twin_tide rule
cost: 3
---
Pairs: {dir}/TWINS.json. The other repo: `{other}`. Last: {last}.

Read the two sides of each pair. {dir}/RULING.json: {"here", "take": "ours" | "theirs" | "merged" | "leave", "why"}. A FORKED pair where both halves matter is
`merged`: write the whole file to {dir}/merged/<here>. A copy that needs its own paths over there is `merged` with `only`: there (or here). Taking the older side needs `over_newer`; dropping a fork's half needs `drops`.
`leave` is right when the copy was changed on purpose for its new home: `line` holds the text, in one side only, that shows it. Which repo is the home of a file is the
owner's call when nothing in them says.

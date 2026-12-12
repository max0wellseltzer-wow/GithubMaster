---
name: Reading Dial Markers
purpose: max-rules
when: Max picks how literally a prompt is read with \code\ / \spec\ (default) / \brief\ / \human\ markers, sticky with \on\,…
source: C:/Autotrade/claude_components/memory/reading-dial-markers.md
---
---
name: reading-dial-markers
description: "Max picks how literally a prompt is read with \"#code\" / \"#spec\" (default) / \"#brief\" / \"#human\" markers, sticky with \"on\", cleared with \"#off\""
metadata:
  node_type: memory
  type: feedback
  originSessionId: 085faced-8dfd-45cc-835a-204df9b7a37a
  modified: 2026-10-16T02:27:39.758Z
---

Max (2026-10-16): "usually I actually do know when I have to worry about you taking me to literally and when I have to worry about you not taking me literally enough." He asked for a coding-perspective reading skill, its opposite, and in-betweeners - built as the reading-dial family (read-as-code, read-as-spec, read-as-brief, read-as-human, reading-dial).

**Why:** both failure directions have cost him work - under-reading ("take me more literally", 10-15) and over-reading vision prompts ("you keep underestimating", 10-07).
**How to apply:** check every Max prompt for a marker ("#code", "#spec", "#brief", "#human", "#dial 1-4", "read as code/human"); "on" / "from now on" makes it sticky until "#off". No marker = spec (letter binding, state each inference). Destructive/outward targets are always read at code level. Related: [[take-max-literally]], [[stop-wasting-tokens]].

---
name: ceiling-check
kind: decide
does: If (nearly) every arm gets every check, the exam cannot rank quality: harden it or use a weaker model.
in: last
out:
exits: pass, harden
cost: 1
---
Read the rows. If every arm scored the full checks (or all but one run), exit harden: add a session, a later
correction, more rulings, or rerun on haiku. Otherwise exit pass. Cost still ranks arms at the ceiling: note it.

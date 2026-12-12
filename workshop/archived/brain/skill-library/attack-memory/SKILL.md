---
name: attack-memory
description: Keep every injection or trap that fooled a judge as a permanent test, like immune memory. Use whenever a prompt, agent or reviewer gets fooled.
---

# attack-memory

1. Save the input and the wrong verdict as a case.
2. Add it to a `prompt-exam` split named `memory`.
3. Rerun that split whenever the prompt or model changes. Old attacks should stay dead.

Parents: Immune systems x trap exam x regression testing

Status: Method only: not yet tested on this project.

---
name: caveman-mode-pick-install
description: Installs one caveman terse-reply hook (core, gate, later or sub) after a yes. Use when the owner picks a caveman mode and asks to "set it up" in a repo.
---

# Caveman mode pick (install)

This version installs the mode the owner chose. The mode is a hook: it writes its line into the session through
one event. The caveman plugin is not needed and not touched. Running the install again is safe.

## Steps

1. Confirm the mode (core, gate, later or sub) and the style (gloss, the default, or terse). If the owner has not
   chosen, run caveman-mode-pick-guide first.
2. Ask, in these words: "Install caveman <mode> in <repo>, with the <style> style? It adds a hook under the repo's
   .claude folder and a line in its settings. Yes or no?" Wait for the answer.
3. Only after a yes, install:
   ```bash
   python -B {{GHM}}/loadout/kits/shrink/caveman/caveman.<mode>/install.py <repo> --style <gloss|terse>
   ```
4. Read the output. It names the event the hook is on.
5. Report:
   ```
   INSTALLED: caveman <mode> in <repo>, style <style>
   event: <the event the output names>
   plugin: not needed, not touched
   next: start a new session in the repo to see it
   ```

## Rules

- Never install without a yes in this conversation.
- Install one mode per repo unless the owner asks for two. Name the event of each when two are asked for.
- A repo that also switches on the caveman plugin gets both. Say so.

## When

Install one caveman terse-reply hook (core, gate, later or sub) into a repo after the owner has chosen it and said yes. Use when the owner picks a caveman mode and asks to set it up in a repo. Writes a hook and a settings entry in the repo, so it asks first and runs only after a yes.

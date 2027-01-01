---
name: beginner-steps
description: Answers "how do I" computer questions with numbered click-by-click steps. Use when Max asks an everyday PC task, says "step by step", "walk me through" or "it's not working", or is frustrated with an earlier how-to.
---

# beginner-steps

On 10-19 the question was *"its a command prompt how do I copy and paste"*. It took four replies:

1. A terse menu of shortcuts with "or" alternatives and conditions ("works if QuickEdit is enabled").
2. A registry table (QuickEdit=1, CtrlKeyShortcutsDisabled=0...). Max: *"figure out how to actually do it before you just make something up."*
3. A live console-mode dump (0x208, VirtualTerminalInput...). Max: *"explain how to copy like I don't already know how to do it. this is incredibly frustrating that you don't understand what I need from my very first question."*
4. Numbered steps: right-click the top bar → Edit → Mark → drag → Enter, one action per line. That one worked.

Both kinds of failure matter. Answer 1 guessed instead of checking. Answers 2 and 3 checked but then **showed the checking** instead of the steps. A person asking how to do something wants to be able to do it, not to learn why it is hard.

## How to answer

1. **Check quietly, if the steps depend on their setup.** Which window, app, OS version, what is installed. Use the cheapest real check (on Windows, which windows a program has open: `live_windows.py <program>`). The result decides which steps you give. It does not go in the reply.
2. **Give one path, as numbered steps, in the first reply.** One physical action per step: "Right-click the top bar", not "Right-click → Edit → Mark → drag". Name things by what they look like ("the bar at the very top of the window, with its name on it"), and say what they will see after a step if it shows that it worked ("The highlight disappears. That means it's copied.").
3. **Add one fallback, then an invitation.** "If nothing appears, ..." and "If you get stuck, tell me the step number and what you see." The step number makes their next message easy to write.
4. **Leave out** registry names, hex codes, API names, file paths and flags (unless they must type one, and then show exactly what to type), plus lists of alternatives and explanations of why. Give those only if they ask.
5. **Lint before sending** when the answer is more than a few lines:
   ```
   python ~/.claude/skills/beginner-steps/beginner_lint.py draft.txt     # or '-' for stdin
   ```
   Flags: NO_STEPS, INSIDER, TOO_MANY_PATHS, CRAMMED_STEP, NO_FALLBACK. Exit 1 means fix it first. The selftest proves it flags the 10-19 first answer and passes the 10-19 answer Max accepted (5/5). The fallback detector accepts "If you do not see", "don't", "can't", "cannot", "did not", "won't", "nothing", "fails", "stuck" (the 10-24 survey saw a false NO_FALLBACK on "If you do not see...").

## When the steps are about a program that is open

On 10-26 (session 22b0013f) the steps were for closing MT5's charts: click the MT5 icon in the taskbar, click inside a price chart, Ctrl+F4 for each of "16 charts". The 16 came from an earlier count, the layout from how MT5 usually looks, and "MT5 is minimized" from nothing. Max: *"you need to stop making assumptions when giving me directions. Its ridiculous I even have to say that"*, then *"seriously how are you messing up so bad?"*. The live window list, read afterwards, showed no chart windows at all (only Navigator, Market Watch, Toolbox and the toolbars), and the window was not minimized. Saved settings, profile files and memory say what was on screen once, not what is on screen now.

1. Before writing steps about a program that is running (MT5, MetaEditor, a browser, a terminal), read its live window list:
   ```
   python -I ~/.claude/skills/beginner-steps/live_windows.py terminal64
   ```
   It is read-only (it clicks and sends nothing). `min=True` on the TOP line means minimized; each child line is a panel, toolbar or document window with its title.
2. Write steps only for windows the list shows. If what they asked about is not in the list, say that in one plain line and ask what they see.
3. Read the list again if the steps depend on something the person may have changed since.

`--selftest` 4/4 (the 10-26 MT5 shape, name forms, the taskbar found live, a missing program lists nothing). Real run 2026-10-27 on terminal64: one window, minimized, 13 titled children (Navigator, Market Watch, Toolbox, toolbars), no chart windows. It sees windows, not what is drawn inside them: a chart's indicators or a dialog's text are out of its reach.

## When it is not a beginner question
If they write in jargon themselves ("set InterceptCopyPaste via reg add"), answer in kind. This skill is for the everyday "how do I" asks. Frustration after a technical answer is the cue to switch to steps, with no apology paragraph. Give a one-line acknowledgement, then the steps.

## Original description

Answer a "how do I..." question about a computer task (copy and paste, open a program, find a file, change a setting, install something, use a shortcut) with numbered click-by-click steps that someone who has never done it can follow, in the FIRST reply. Check the person's real setup quietly first (for a program that is open, its live window list via live_windows.py), then show steps rather than the investigation. Ships a lint that flags a draft with no numbered steps, insider text (registry keys, hex values, flags), too many alternatives, crammed steps or no "if it does not work" line. Use this whenever Max or anyone asks how to do an everyday thing on their PC, says "explain like I don't know how", "step by step", "walk me through", "it's not working", or sounds frustrated with an earlier how-to answer - even when the question is short or casual (e.g. "/btw how do I copy"). Pairs with terminal-copy-paste, plain-terms and read-as-human.

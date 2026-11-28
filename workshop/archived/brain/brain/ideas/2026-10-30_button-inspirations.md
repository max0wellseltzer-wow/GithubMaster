# Button inspirations for max-buttons (experimental, 2026-10-30)

Max asked for "new inspiration and inspirations" on the mode buttons. Parent: the brainstorm in
`brain/handoffs/2026-10-30_1624_1a81a199.md`, which became the six buttons of `9bb2dd45`.

**All nine are built (2026-10-30, at Max's order), tested in the mod's test suite, not yet pressed live.** Token rule Max set:
nothing is added to Claude's prompt, and the only things that spend tokens (🎯, ⏰) run only on his press.
Where the build differs from the idea below:
- 2: a toast can't hold a button (`ToastOptions` is only `timeoutMs`), so past the line the 📦 button is renamed
  "Hand off before the limit" and the toast points at it.
- 4: hotkeys are letters (m, l, o), since a digit in an empty box can answer a Button. They work only while the band has
  focus (ctrl+x tab), which is the engine's design.
- 1: leaving Audit turns 🔒 off only if Audit turned it on; a 🔒 pressed by hand stays.
- 6: figures are per step from `cap_stats.json`, and say "nothing measured yet" until there are some.
- 8: whether a classify call passes through the `model.complete` hook is unproven live, so its token count may read 0 until
  checked; the report then shows suggestions with no cost.

## Most worth trying, in this order
1. **Audit profile.** A fifth 🎛 choice: 🔒 look only on, Sonnet helpers, cap on. For "read everything and tell me, touch
   nothing". Look only sits outside the profiles today, so a profile would have to switch a safeguard on, and Defaults
   leaves safeguards alone. Decide whether leaving Audit also turns it off.
2. **Handoff at the limit.** When 🛡 fires, offer the handoff button in the same toast row, so a long job lands before
   the limit stops it.
3. **1× presets.** "Next reply: Deep" as one press, not 1× and then three more presses. Uses the 🎛 row while armed.
4. **Hotkeys.** `ButtonProps.hotkey` exists (engine types, line 1124). ⚡, 🔒 and 1× are the ones pressed under pressure.

## Worth a look
5. **Per-project profile.** Remember Mine by cwd: Frugal in tv-harvest, Deep in tv-lab.
6. **Cost preview.** The ⚡ question already prints what a model switch rereads. Do the same for 🎚 and 🤖, from
   `cap_stats.json` and real step usage rather than guesses.
7. **Wait for the reset.** Past the guard line, a button that waits for the limit's reset time and then sends a saved prompt.
8. **Pick the mode from the prompt.** The engine types mention a classify call (line 1427; read it before trusting this).
   A cheap call labels the prompt easy or hard and suggests ⚡ or Full. Suggests only, never switches. It spends tokens to
   save tokens, so measure it first.
9. **Weekly button report.** Which modes ran, how much the caps cut, what the guard did. Ties into the 2026-11-15 /usage
   check named in the handoff above.

## Limits found while building
- A hook can't see an agent definition's own model when the call names none, so 🤖 sonnet leaves Explore alone.
- 🔒 look only reads command text, so a script it runs can still write. It stays a safeguard, not a lock.

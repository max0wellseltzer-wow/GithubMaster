## ghm, ghm help, ghm version

Give the user this, as is (for "ghm version": just the first line and the update line).

**ghm-free 3.2.0** (GithubMaster Jr): makes the free limit last and remembers your work across fresh chats.
- `ghm setup`: once, so ghm is on in every chat. `ghm doctor`: checks that everything works.
- Every 8 messages (or after big pastes) a reply ends with a **ghm continue** block: copy it, open a new chat,
  paste. Say `handoff` to get one any time. Ignore it and reminders shrink to one line.
- Taste you state ("I hate exclamation marks") is remembered for every chat.
- Design memory: `ghm canon` (keep exact colours, fonts, every version), `ghm tree` (all versions as branches),
  `ghm why <version>` (why it exists or was dropped), `ghm back to <version>`.
- `ghm rooms`: the 38 playbooks (apps, documents, debugging, writing, design, video...).
Update: remove ghm-free in Customize > Plugins, then upload the new zip.

## ghm doctor

Check each, then reply with one line per check, `ok` or `fix: <the one thing to do>`, nothing else:
1. **ghm**: loaded (you are reading this): ok, ghm-free 3.2.0.
2. **Code**: run `python3 -c "print('ok')"`. No tool to run code, or it fails: fix: Settings, Capabilities, turn on
   Code execution and file creation.
3. **On in every chat**: your saved memory or project instructions hold a line that loads the ghm skill. If not:
   fix: send `ghm setup`.
4. **This chat**: count the user's messages; say how many and when the next block is due (at 8, 16, 24...).
5. **Canon**: only if a CANON.md is attached or saved: run `canon.py check` on it (canon room's scripts) and pass
   on its first problem line, or ok.

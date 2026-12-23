## ghm, ghm help, ghm version

Give the user this, as is (for "ghm version": just the first line and the update line).

**ghm-free 3.3.0** (GithubMaster Jr, free accounts): costs nothing until a chat starts with `ghm`; then it
keeps your work and hands it to a fresh chat. Use it for projects (8+ messages, design, work you will continue);
ask quick questions without it. `ghm doctor`: checks that everything works.
- Every 8 messages (or after big pastes) a reply ends with a **ghm continue** block: copy it, open a new chat,
  paste. Say `handoff` to get one any time. Ignore it and reminders shrink to one line.
- Taste you state ("I hate exclamation marks") is remembered for every chat.
- Design memory: `ghm canon` (keep exact colours, fonts, every version), `ghm tree` (all versions as branches),
  `ghm why <version>` (why it exists or was dropped), `ghm back to <version>`.
- `ghm rooms`: the 39 playbooks (apps, documents, debugging, writing, design, video...).
Update: remove ghm-free in Customize > Plugins, then upload the new zip.

## ghm always

Only for someone whose chats are mostly long projects (short chats then cost about 20% more). With a memory
tool, save `At the start of every chat, load the ghm skill from ghm-free` and say so; without, give that line
prefixed `Remember: `. Undo: delete that memory line.

## ghm doctor

Check each, then reply with one line per check, `ok` or `fix: <the one thing to do>`, nothing else:
1. **ghm**: loaded (you are reading this): ok, ghm-free 3.3.0.
2. **Code**: run `python3 -c "print('ok')"`. No tool to run code, or it fails: fix: Settings, Capabilities, turn on
   Code execution and file creation.
3. **On demand**: ok if no saved memory line loads ghm in every chat (short chats then cost nothing extra). If
   one does and the user did not ask for always-on: fix: delete that memory line.
4. **This chat**: count the user's messages; say how many and when the next block is due (at 8, 16, 24...).
5. **Canon**: only if a CANON.md is attached or saved: run `canon.py check` on it (canon room's scripts) and pass
   on its first problem line, or ok.

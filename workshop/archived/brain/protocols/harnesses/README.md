# Harnesses

A **prompt** is one job: it is finished once it is answered.
A **harness** is standing orders with no job of its own: it wraps whatever job comes next and stays in force.

That is judged by what a text does, not what it calls itself. One harness per file, in a folder named for its purpose. The 💬 Prompts pane reads this folder, under its 🧷 Harnesses tab.

| folder | purpose |
|---|---|
| `start/` | Set a session up |
| `stay-on-goal/` | Keep the work pointed at the goal |
| `stay-honest/` | Keep claims and agreement honest |
| `discover/` | Find something new |
| `audit/` | Test what is already claimed |
| `create/` | Make things under pressure |
| `harden/` | Add-ons that tighten another harness |
| `trade/` | Hunt for market edges |
| `revive/` | Carry a method or a saved mind into a new session |
| `projects/` | The standing orders of Max's own projects |
| `max-rules/` | One rule each from Max's old memory; `DECISIONS.md` wins where they differ |
| `roles/` | Who to be: expert roles from other people's collections |
| `roles-science/` | Who to be: one role per scientific field |
| `code-rules/` | Other people's rules for coding in one stack |
| `outside-projects/` | The standing orders of other people's projects |
| `older-versions/` | Superseded versions, kept because each text differs |

To add one, drop a `.md` file in a folder. It shows up under its file name; this optional header gives it a name and a line on when to use it:

```
---
name: Short Name
purpose: folder-name
when: One line on when to wear it
source: where it came from, if it was copied
---
```

A new folder shows up in the pane as a new purpose. These files are copies; the originals stay where `source` says. `projects/` and `max-rules/` follow their originals each time `brain/snapshot.ps1` runs `refresh.py`; the other folders stay as filed.

`roles/`, `roles-science/`, `code-rules/` and `outside-projects/` are other people's text, not read line by line. Sent from the pane they become instructions, so read one before trusting it: two in `outside-projects/` (`davila7-loki-mode`, `plugin-ruflo-2`) show `--dangerously-skip-permissions` commands.

## What was left out when the computer was compiled (2026-11-01)

- Prompts: texts with one job, such as graders, referees, Fabric patterns, and agents whose name says one fixed job (a changelog generator). An agent counts as a role when its name says who it is or its text opens as a persona. This was sorted by rule from names and first lines, not read file by file.
- Skills: each does one named job when triggered.
- Texts for a person, not an AI (Boot Sheet, Cagewright for humans); reports about protocols (Rent Ledger, Self-Study, Big Picture); live state (`STATE_PACKET.md`).
- Temporary copies in `~/.claude/jobs`, trash folders, tool output and logs. The search skipped AppData, program folders, folders named `lib`, `dist`, `build` or `cache`, files outside 200 bytes to 400 KB, and file types other than text and rule files.
- Max's private folder was never opened.

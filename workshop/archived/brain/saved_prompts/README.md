# saved_prompts

Prompts that would otherwise live only in a chat transcript, saved two ways:

- `originals/`: exactly as sent. Max's messages are kept word for word, typos included, because they are his words.
  Next to them are the briefs Claude wrote for its own sub-agents, and the workflow scripts that built agent prompts
  in code. The only change from the transcript is that cloud-session share links are replaced by a placeholder.
- `templates/`: one reusable prompt per file. Each is lightly edited so that the occasion's specifics are blank. The
  wording is otherwise unchanged. Fill each `{{BLANK}}` before sending. The file's Blanks table says what goes there
  and what was there the first time.

Each template starts with a short header (`name`, `purpose`, `when`, `source`, `blanks`), the same shape the
harnesses use, so the 💬 Prompts button can show it. `brain/_me/mods/max-buttons/scan/scan_prompts.py` lists
anything under `C:\Autotrade` whose path contains "prompt". Run it again after adding files here.

This folder is not `living_prompts/`, which holds prompts the living-prompt skill runs. It is also not
`living_prompts/prompts_zip/`, which only Max writes.

## Adding to it

1. **Max's messages.** Pull them from a session transcript (`~/.claude/projects/<dir>/<session>.jsonl`). Take the
   `user` entries that are not tool results. Messages Max sends during a turn are inside the text "The user sent a
   new message while you were working:". Append them, verbatim, to
   `originals/<date>_<where>-<session8>_max.md`.
2. **Agent briefs.** Take the first `user` entry of each `subagents/agent-*.jsonl` and append it to
   `originals/<date>_<where>-<session8>_agent-briefs.md`.
3. **Workflow scripts.** Copy them from `workflows/scripts/` into `originals/workflows/`.
4. **Before committing,** search for links, keys and tokens (root CLAUDE.md limit 3).
5. **New templates.** Make a template only for a prompt worth sending again. Blank only the specifics.

## Index

See `templates/INDEX.md`.

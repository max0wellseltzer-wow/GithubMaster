---
name: session-ledger
description: How to keep Max's prompts, what each produced, the soft work, and a resume-here page so a long session survives compaction, a new window or a second Claude. Use at the start of a long session, after each big step, before a context compaction, and whenever Max says do not forget my prompts.
---

# session-ledger

Max, 2026-10-11: "DO NOT FORGET ALL MY BRILLIANT PROMPTS" and "make very sure you maintain and sustain the context". Files that exist
for this: `MAX_PROMPTS_2026-10-11.md` (his words, shared), `SESSION_LEDGER_2026-10-11_*.md` (one per session), `MAX_ONLY_*.md`.

1. **Prompts verbatim.** Typos stay. The transcript (`~/.claude/projects/<project>/<session>.jsonl`) records every message,
   including ones sent mid-turn as `queue-operation` lines with `operation: enqueue` and the text in `content`; ordinary messages are
   `user` lines. Extract both, drop system notices, cross-session messages and command echoes, de-duplicate, keep timestamps and line
   numbers. Do not rely on the compaction summary for wording.
2. **One ledger per session, four parts:** (a) prompts in order; (b) what each produced (commit id, file, number); (c) soft work: ideas,
   half-built plans, findings that live only in conversation or scratch; (d) the open queue, with who owns each item.
3. **Put a RESUME HERE block at the top**: the three commands to run first, the files to read, who owns which files, the rules that cost
   time when forgotten, and what Max wants. Update it whenever the state changes materially.
4. **Copy small scratch worth keeping** into `receipts/<date>_<session>/` (scripts, extracts). Large regenerable files go on a delete
   list that Max approves; nothing is deleted without him.
5. **Memory notes** (`~/.claude/projects/.../memory/`): one project note for the state, one feedback note per lesson about how Max wants
   to work; then `python tools/claude_sync.py` to mirror them into the repo.
6. **Pitfall:** the guard blocks writing any file whose text contains Max's canary test command. Describe that prompt ("his guard
   canary test command") and point to the transcript line instead of quoting it.
7. **Two sessions, one archive:** each appends its own prompts under its own heading; claim the pen (`python -m tv_core.writer status`)
   or commit files by name; tell the other session the commit id.
8. **Redact secrets before archiving a prompt.** Max sometimes pastes a real API key and secret into the chat (2026-10-11: an
   Alpaca paper key). A verbatim archive that is committed and pushed would publish it. Before writing any prompt into a repo file,
   replace anything that looks like a credential with `[REDACTED: <what it was>]`: the guard also blocks commands and writes that
   embed one. Patterns to catch: lines with "key", "secret", "token" or "password" followed by a long value; Alpaca key ids
   (`PK` or `AK` plus 18-24 capitals/digits); 36-50 character mixed-case secrets; `Bearer ...`; `sk-...`. Say in the archive that a
   redaction happened and where the original is (the transcript only).

## The tool (ships with this skill)
```
python ~/.claude/skills/session-ledger/prompt_ledger.py append MAX_PROMPTS_<date>.md <session>.jsonl --heading "session a1"
python ~/.claude/skills/session-ledger/prompt_ledger.py verify MAX_PROMPTS_<date>.md
python ~/.claude/skills/session-ledger/prompt_ledger.py --selftest
```
Extracts prompts from a transcript (`user` lines and `queue-operation` enqueue lines; notices, tool results and
duplicates dropped; timestamps and line numbers kept), redacts credentials per rule 8, and appends them verbatim with a
sha256 per entry. It only opens the archive in append mode and refuses to append when any earlier entry's text no longer
matches its hash (an entry "tidied" or a typo "fixed"), so prior entries cannot be silently rewritten.

## Mid-turn prompts arrive as queued_command attachments (2026-10-15)

Rule 1 names `queue-operation` enqueue lines. Current Claude Code transcripts ALSO record a prompt typed while Claude
is mid-turn as a `type: "attachment"` record with `attachment.type == "queued_command"` and the text in
`attachment.prompt` (a string or a list of text blocks). A reader that takes only `type: "user"` records misses them:
on 2026-10-15 (18:03Z) two prompts were missing from the archive list - a pasted cloud work order and Max's newest
message - because both arrived mid-turn, and the transcript had to be searched by hand (get_prompts.py, find_text.py,
dump_prompts.py, append_prompts.py, written twice across sessions).

Counted in transcript 4443f5bc (2026-10-16): 43 queue-operation enqueue records, 50 queued_command attachments (39 of
them notices such as <task-notification>, 11 real prompts), and the same mid-turn prompt usually appears in BOTH
shapes - so de-duplicate by text. Result: 35 distinct prompts (24 user, 8 enqueue-first, 3 attachment-only).

Tool (put `prompts_from_transcript.py` in this skill's folder, beside prompt_ledger.py; it imports its redact()):
```
python prompts_from_transcript.py <session>.jsonl --count                       # PROMPTS mid-turn=3 ... total=35
python prompts_from_transcript.py <session>.jsonl --against MAX_PROMPTS_<date>.md --out new_prompts.md
python prompts_from_transcript.py --selftest                                    # 5/5
```
It drops tool results, isMeta/compact summaries, command echoes and any text starting with "<" (notifications,
Monitor events), keeps transcript line numbers and timestamps, tags `[mid-turn]`, and with --against drops prompts
already archived (whitespace/CRLF-insensitive). Planted 1, caught 1 (the queued_command branch disabled).
Review new_prompts.md, then append with prompt_ledger.py so the sha chain covers them.

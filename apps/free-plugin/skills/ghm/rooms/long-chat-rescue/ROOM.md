<!-- ghm room long-chat-rescue: SKILL_DIR below means this folder, rooms/long-chat-rescue/ inside the ghm skill -->

# Long-chat rescue

Long chats degrade in predictable ways. Name the pattern, apply the fix, and when the chat is past saving, compress it into a summary the user can keep or carry to a fresh chat. For the paste-into-new-chat packet itself, the handoff-packet skill writes it; this skill decides whether and how.

## 1. Diagnose

| Pattern | Symptom | Fix |
|---|---|---|
| Lost in the middle | Facts from the middle of the chat are missed; the start and the latest turns are remembered | Restate the key facts now, at the end of the message |
| Poisoning | A wrong claim or error got into the chat and keeps being reused | Remove it, do not argue over it: start from a summary that leaves it out, or mark it "WRONG, ignore" |
| Distraction | Answers drift to irrelevant material pasted earlier | Say which pasted material still matters; drop the rest |
| Confusion | Two tasks are mixed in one chat and the answers blend | One task per chat; summarize and split |
| Clash | Two instructions or sources disagree and the answer silently picks one | List the conflict, ask the user which wins |

Before blaming the chat: check the same request works in a short chat. If a short chat fails too, the problem is the prompt (vague, missing constraints), not the length.

## 2. Fix by compressing

Trigger early (a long chat degrades sharply, not gradually): when the chat has many exchanges, large pastes or two tasks. Do not wait for failure.

Summary template (fill every section; an empty section is a visible gap, not an omission):

```
GOAL: what the user is trying to get done
FILES / ARTIFACTS: each file, document or output made or changed, with full name and what changed (function names, not just file names); also files read but unchanged
DECISIONS: each choice and the reason, one line each
FACTS: exact names, numbers, error messages, codes, versions that must not be re-derived
CURRENT STATE: what works, what fails, with counts
NEXT STEPS: numbered, first item first
```

Add or rename sections to fit the job: a debugging chat needs ROOT CAUSE and ERROR MESSAGES; a migration needs SOURCE and TARGET.

Rules:
- Keep the exact strings: file paths, error text, identifiers, numbers. These are what go missing first, and re-fetching them costs more than the summary saved.
- On a second round, summarize only what is new and merge it into the existing sections. Do not rewrite the whole summary from scratch: each rewrite loses details.
- Drop dead ends and pleasantries; keep a dead end only when it stops a repeat (one line under DECISIONS).
- Optimize for total effort to finish the task, not the shortest summary.

Carry the user's words, not your paraphrase:
- Copy rulings ("never", "always", "only ...") and the newest messages word for word, and restate the last request verbatim. A summary loses rulings; in a Claude Code measure only 17% of user constraints survived compaction. Where summary and the user's words differ, the user's words win.
- Name tool outputs nothing later refers to (listings, greps, whole-document reads) and drop them before summarising. Keep the reads and test results a later edit relies on.

## 3. Check the summary

After any summary or rewrite, diff old against new: list the numbers, paths and names that vanished (and quoted strings and commands kept; check both directions), and say what would be lost. A claim with a single supporting source is kept, labelled [weak]. Do the diff by eye or with a short script (`re.findall` for numbers and paths in each text, then a set difference).

Ask five test questions of the summary alone: what was the original error, which files changed, what was decided about the main issue, what is the next step, what constraints did the user set. If any answer is missing or guessed, the summary lost something: add it.

Then tell the user in one line: keep working with the summary pinned at the top of the next message, or paste it into a fresh chat.

## Find what you keep re-sending

If the user uploads their claude.ai export (Settings > Privacy > Export data > conversations.json) or a pasted chat,
run `python3 -I scripts/repeats.py <file>`. It shows how much of what they send repeats earlier text and lists blocks
pasted into 2+ chats. Offer to turn those blocks into one Project file or pinned note, sent once instead of every chat.

Source: https://github.com/muratcankoylan/Agent-Skills-for-Context-Engineering (MIT)

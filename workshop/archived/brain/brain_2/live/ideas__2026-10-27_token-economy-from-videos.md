# Token economy: tips from two videos, checked against our setup (Max, 2026-10-27: "A B D yes")

Sources: YouTube 9ToOfgZ4qqQ (context-bloat audit) and V0XbuApxlhg (Chase AI, prompt caching). Both transcripts were
read in full. Prices are the video's numbers; check the pricing page before relying on them.

## The big one: the prompt cache
- The cached history is billed far below the full input price (the video says ~20x cheaper). The cache lives for 1 hour
  after the last message. Each message resets the hour.
- After more than an hour away, the next message re-bills the whole history at full price. Before leaving a big
  session: write a handoff (handoff-pack / spore-handoff) to disk. When back: /clear and point the new session at it.
- These reset the cache mid-session (from the Claude Code docs, as quoted in the video): switching /model, changing
  effort, toggling /fast, connecting or disconnecting an MCP server (Chrome too), plugins, denying tools, /compact,
  upgrading Claude Code. Do them at the start of a session, not 400k tokens in.
- The first video's "message 30 costs 31x message 1" ignores the cache. The second video is right.

## Habits (Max's to keep; Claude can't do these for him)
- /clear between unrelated tasks. The brain, DECISIONS.md and git hold the state.
- When an answer goes wrong: Esc Esc (or /rewind) and edit the earlier prompt, instead of sending a correction.
  This doesn't delete the transcript.
- Plan mode before anything non-trivial.

## Checked against our files on 2026-10-27
| Tip | State |
|---|---|
| Lean CLAUDE.md with pointers to detail files | Already: global 50 lines, Autotrade 51 lines |
| MCP tool definitions bloat every turn | No user MCP servers; Chrome tools are deferred. Nothing to do |
| Compact before quality drops | Already: `autoCompactWindow: 150000` plus the compact_warn hook. No override added |
| Skill listing bloat | Mostly handled: `skillOverrides` makes ~1,200 skills name-only, `skillListingBudgetFraction: 0.03`. Pruning near-duplicate skills (choice C) is still open, "later" |
| Bash output cut off, so commands get rerun | Done 2026-10-27: `BASH_MAX_OUTPUT_LENGTH=150000` added to the user settings (the project setting already had it) |
| Deny rules for folders Claude never needs | See the "Deny rules" section below |
| Cheaper model for subagents | Not adopted. It would be a new rule, so it needs Max's OK |

## Deny rules (added 2026-10-27 to ~/.claude/settings.json, permissions.deny)
- These stop the Read tool from opening tool caches that never help with coding: `**/.venv/**`, `**/__pycache__/**`,
  `**/.pytest_cache/**`, `**/.mypy_cache/**`, `**/.ruff_cache/**`, `**/.hypothesis/**`, `**/node_modules/**`,
  `**/*.egg-info/**` and `.git/objects/**`, all under C:/Autotrade. Git itself still works, because it runs through the shell.
- A scan of the folder found 93 `__pycache__`, 22 `.ruff_cache`, 17 `.mypy_cache`, 11 `.pytest_cache`, 12 `*.egg-info`
  and 1 `.venv` folder.
- Not denied: `data/` (35 GB; code sometimes reads samples from it), `tv-screener/` (960 MB) and a single `build/`
  folder. Max, 2026-10-27: "no" to denying them.
- Cheaper model for subagents: Max, 2026-10-27: "no".

## Handoff watcher (built 2026-10-27; Max: "build it if it will likely cost less then it will probably save")
- `~/.claude/hooks/handoff_watch.py` (UserPromptSubmit, 30 s timeout). In a session over 60k tokens it has Claude start a
  5-minute session timer. The hook blocks each tick for free until Max has been quiet 45 min, then lets one through:
  Claude writes `brain/handoffs/<date>_<time>_<session>.md`, commits it, and ends with "🧳 Handoff ready: ... type /clear".
- 🧳 means "this session wants /clear and its handoff is written". No other hook, skill or brain file used it.
- Live test: tick 1 blocked; tick 2 leaked because the hook passed its 10 s limit (slow Python start on 3.9 GB), so the
  limit is now 30 s and a leaked tick says "reply ." to stay cheap. After that, ticks were blocked and none leaked.
- The timer dies with the window. Task notifications don't count as Max typing.

## Handoff v2 and the saver audit (2026-10-28, LP-005)
- Type "handoff" (or "handoff now", or 🧳) for a note at once, even in a short session. If nothing is open, Claude
  writes no file and says "🧳 Nothing open: this window can be closed."
- A note starts "Status: OPEN" and has a "## Exact next step". At session start, `pulse.ps1` lists open notes from the
  last 2 days. A later prompt that names a note adds it to `~/.claude/hooks/state/handoff_watch/resumed.txt`, and pulse
  stops listing it.
- The status line shows "🧳 /clear, then read the handoff" and, in red, "cache cold: next msg re-sends Nk" once the
  next message would re-bill 30k tokens or more.
- 24 h of hook output, by real timestamps: AFTER COMPACTION 10,775 tokens (19 fires, it restores context), TOPIC
  SWITCH 3,819 (34), PreToolUse allow ~2,600 (527), GENOME 876 (7), REQUIRED CONTEXT 540, TRANSCRIPT MISSING 270,
  HANDOFF 391. WHISPER, ruflo routing and the EXTREMELY_IMPORTANT injector no longer fire.
- Two savers cost more than they saved: on the 327 MB transcript `compact_warn.py` took 98 s (timeout 10 s) and
  `handoff_watch.py` 115 s (timeout 30 s), so both were killed every prompt and did nothing. Both now read only the
  last 4 MB: 0.9 s and 0.4 s. `turn_log.py` warned TRANSCRIPT MISSING on a session's first prompt, before Claude Code
  makes the file: 5 of 5 fires were false. It now waits for the second prompt.
- The daily `~/.claude/scripts/unattended_audit.py` now times each per-turn hook on the largest transcript and reports
  HOOK_SLOW past half its timeout, so this can't creep back unseen.
- Proposed, not built (needs Max): a cold-window guard that blocks the first prompt to a cold, handed-off session once
  ("resend to go on anyway").
- Considered and dropped: a handoff before compaction. `after_compact.py` and the summary already carry the state.

## Rejected (could hurt us)
- The first video's Google Drive "audit skill": unreviewed code. We have context-audit, token-thrift and token-usage-guide.
- Letting /doctor trim CLAUDE.md: that changes rules without asking Max. Read-only use is fine.
- Sending work to Codex or GPT models: code leaves Anthropic, so there's a secrets risk. Max decides.
- Caveman or ponytail terse-output add-ons: they only save output tokens (a small part of the bill) and fight plain-terms.
- Swapping MCP servers for CLIs: no gain here, and it would break the "don't switch off MCP" rule.

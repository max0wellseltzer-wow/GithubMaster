---
name: skill-usage-audit
description: The every-16-days token check - run tools/usage_meter.py against the baseline in brain/ideas/2026-10-29_token-cuts.md, count which custom skills sessions used, say which to install or uninstall by the break-even rule, and add one dated line to the note. Use when the 16-day check is due, or when Max asks whether usage went down, or "should we install more skills" / uninstall skills.
---

# skill-usage-audit

Max's rule (global CLAUDE.md, 2026-10-30): every 16 days, compare usage to the baseline. /usage only shows plan
limits (`MSYS_NO_PATHCONV=1 claude -p "/usage"` prints them; in Git Bash, without the prefix it becomes a paid prompt), so this reads the transcripts instead. Born in session ac5d97f1 (token diet).

## Steps
1. Window: the 16 days after the last line under "Every 16 days" in `brain/ideas/2026-10-29_token-cuts.md`.
2. `python tools/usage_meter.py --since <start> --until <end>` (about 80 s; a heavy job, run nothing else heavy).
   Compare "weighted a day" and the cache-read share with the baseline (49.14 M a day, 68% cache reads).
3. `python skill-library/skill-usage-audit/skill_use.py --since <start> --until <end>`: the share of sessions that used
   each custom skill.
4. Break-even for installing: an installed description costs ~50 tokens in every session; a librarian lookup costs
   ~300-600 tokens only in the sessions that need it. So:
   - used in more than ~15% of sessions and not installed: suggest installing it;
   - installed (`~/.claude/skills`, `.claude/skills`) and used in under ~5%, with no hook needing it and not
     typed by Max as a slash command: suggest uninstalling it.
   Suggest only; install or uninstall after Max says yes.
5. Add one line under "Every 16 days": the window, weighted a day against the baseline (% change), the cache-read
   share, the top 3 skills with their shares, and what Max decided. Commit the note by name and push.
6. Tell Max in a few lines: up or down, by how much, the likely driver (long sessions show as a high cache-read
   share), and any install suggestion.

## Checks
`python tools/usage_meter.py --selftest` and `python skill-library/skill-usage-audit/skill_use.py --selftest`.

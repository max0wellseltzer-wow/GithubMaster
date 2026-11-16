---
type: finding
source: 8c791a69777c93dc.txt
sha256: 8c791a69777c93dc1b3bb15dc497518b344dfc093364f43fb6b7dd35463f125d
characters: 22676
generated: { by: claude/haiku, at: 2026-11-16T18:47Z }
verified:
---

- Keep CLAUDE.md to facts Claude cannot read from the code, such as legacy services that aren't referenced anywhere. Stack and file locations can go. "your cloudmd file should only include the things that claude cannot see from your code"
- Remove emphatic markers like "important" and "never do this" from instructions, since they can push the model off track. "But with today's models, you really don't need that and it can actually make the model go off track."
- Run the `doctor prompt audit` command to find CLAUDE.md and skill content that a specific model no longer needs. "we actually have a command for this called doctor prompt audit"
- Configure auto mode's trusted repos, buckets, domains, and always-allow or never-do rules in plain English in your settings, since that text goes to the classifier. "you can configure auto mode in your own settings just in plain English."
- Use deny rules for anything that must never happen, because a matching call is blocked before the auto mode classifier sees it. "if a tool call matches a deny rule, the classifier never even sees it."
- Make a rule when a mistake can't be undone, such as discarded uncommitted changes or a secret read into the transcript, and leave reversible mistakes to the model. "if clot gets as wrong once, can I take it back?"
- Use a sandbox when you need to limit what a command's child processes can reach, because permissions only gate the top-level call. "permissions only decide if a tool call runs, but they cannot limit what it can reach once it's running."
- Make hook scripts exit with code 2 on failure, because exit code 1 lets Claude mark the task complete anyway. "make sure that your scripts exit with a twoexit code because that's what actually sends Cloud back to fix it."
- Attach hooks to fixed points, such as running the linter after each file edit and the relevant tests when a task is marked complete. "every time it edits a file we can run our llinter"
- Ask Claude to show the actual command output for each verification step, since no one is there to watch the run. "I also like to ask it to show the actual output because you weren't there to see it."
- Make CI the common gate for every session's pull request, because it runs the same checks no matter how the session was set up. "your CI runs the same checks on every one of them, no matter how that session was set up"
- Have a fresh session with its own context review each PR rather than the session that wrote it. "every PR gets reviewed by cloud first. So not by the session that wrote it."
- Store API keys as network secrets so Claude can use them without the value being sent to the model. "it can use it without actually ever sending it to the model."

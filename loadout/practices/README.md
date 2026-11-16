# Practices

Agreed ways of working that no hook can enforce. Each is Max's ruling, dated, in as few words as it takes.
A practice is words, so it costs tokens wherever it is shown: one goes in a workspace only when Max puts it
there. A rule a hook can enforce is a guard or a check, never a practice.

| Practice | The ruling | From |
|---|---|---|
| Blocked while Max is away | Put the question in his inbox (`memory.py add working "<title>" --ask "<question>"`). Then use judgement: carry on only with work that does not depend on the answer and is safe to do out of order. If nothing is, stop and say so. Never work around the block. | Max, 2026-11-16 |
| A rebuild is Max's decision | A session never starts a second build of something that exists: no versioned workspace, folder or file, no island of new code beside the old. It asks first. | Max, 2026-11-16 |
| One writer per folder | Two sessions on one project each work in their own git worktree (`claude -w <name>`), never in the same folder. | Max, 2026-11-16 |
| Only installers add a check | A session cannot add, edit or remove a line in `config/checks.txt`. | Max, 2026-11-16 |

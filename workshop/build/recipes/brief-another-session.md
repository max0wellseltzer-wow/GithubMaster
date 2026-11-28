# Recipe: brief another session

**Use it:** work another session (cloud or local, started now or later) should do without you there.
**Why:** a new session knows nothing. The brief is its whole context. `18-the-stackable-brief.md` started
hundreds of cards of work across sessions; it worked because it named what to read, what is known, the exact
form of the output, and what not to do.

## Steps

1. `makeGHM.py ticket <map> <slug> "<the assignment in one line>" --type brief` fills `templates/brief.md.tmpl`.
2. Fill each section. Hard rules:
   - The aim in Max's words, quoted, dated.
   - "Read first": at most four pages, each named by path. "Do not re-derive."
   - The output's exact form, with a real file to copy.
   - The findings already made, each with where it is recorded.
   - How it is proven (a command), and what number would mean failure.
   - Questions for Max, asked BEFORE the session starts. His answers go at the end of the brief.
3. Commit and push the brief first: a new session starts from the repo, not from your worktree.
4. Start it: `python -B workshop/build/makeGHM.py prompt <map> <NN>` prints the whole first message (read, check
   the frontier, claim, work in a worktree, resolve, close, gate, push, end with RESULT / FILES / OPEN). Paste it
   into a new session. From a cloud session: the `create_session` tool with that text as its prompt.

## Real example

`workshop/vaults/wayfinder/first-whole-preset/18-the-stackable-brief.md` (big; read its headings with grep
`^## ` first).

---
name: expect-run
description: Adds a '# expect:' comment so only surprising command output is read. Use for commands run again and again with the same output (tests, builds, git status), or when that output costs too much.
---

# Expect run

A command that ends in `# expect: <text>` says what it should print. When it exits 0 and every expected piece
appears in its output (letter case aside), the session is told "as predicted" and not shown the output. Only a
surprise comes back in full.

## Steps

1. Check the hook is set up in the repo: `grep -n trim_predict <repo>/.claude/settings.json`.
2. If it is not set up, ask the owner: "Add the expectation hook to `<repo>/.claude/settings.json`, with a
   one-line reminder at each start?" Wait for a yes. Then install:
   ```bash
   python3 -B {{GHM}}/loadout/kits/shrink/trim/trim.predict/install.py <repo>
   ```
   Do not count on "as predicted" in the session that installs the hook: the output came back in full there. Expect
   it from the next session.
3. Write the command with its expectation after `# expect:`:
   ```bash
   pytest -q # expect: 42 passed
   git status # expect: On branch main;; nothing to commit
   ```
   Separate several expected pieces with `;;`.
4. Read the result. "As predicted" means the command did what it should, and nothing else needs reading. Any other
   output is the full output of a surprise: read it normally.
5. Keep expectations to text that does not change: no times, counts that move, or ids.

## Report

```
EXPECTED: <command> # expect: <text>
result:   as predicted | surprise (output read)
set up:   yes | no (asked owner)
```

## Rules

- Never write an expectation you have not seen come true. Check it once first.
- The `# expect:` text is removed from the command the hook sees; the command itself is not changed.

## When

Write what a shell command should print as a trailing "# expect:" comment, so the session reads only output that surprises it when the command goes as predicted. Use for commands run again and again with the same output (tests, builds, git status), or when such output costs too many tokens.

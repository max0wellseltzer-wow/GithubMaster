---
name: plugin-live-proof
description: Proves a plugin works in a real headless session with a throwaway HOME. Use when a plugin or its hooks changed, asked 'does it really work', or before calling it ready.
---

# Plugin live proof

Unit tests run a hook's script. They do not show that Claude Code loads the plugin, fires the hook, passes it
`CLAUDE_PROJECT_DIR`, or that the hook writes into the session's repo and not into the plugin's own cached copy.
One real headless run shows all of that. It costs one small-model session (Haiku), a minute or two.

## Steps

1. Run the plugin's own fast checks first (its selftests, a smoke run, `claude plugin validate <dir>` if allowed).
   A live run is for what they cannot see, not a replacement.
2. Make a throwaway HOME, so the owner's real `~/.claude` (their plugins, settings, skills) is never touched:
   ```bash
   S=<scratchpad>/plugproof; H=$S/home; mkdir -p $H/.claude
   cp ~/.claude.json $H/ 2>/dev/null; cp ~/.claude/.credentials.json $H/.claude/ 2>/dev/null   # login only
   ```
   Copy only what login needs. Copying the whole `~/.claude` brings the owner's installed plugins along and the
   run no longer shows this plugin alone. Where login is by `ANTHROPIC_API_KEY`, `CLAUDE_CONFIG_DIR=$H/.claude`
   isolates the same way.
3. Install from the local folder (the repo that holds `.claude-plugin/marketplace.json`):
   ```bash
   HOME=$H claude plugin marketplace add <repo>
   HOME=$H claude plugin install <plugin>@<marketplace-name>
   ```
   After a change, `HOME=$H claude plugin marketplace update <marketplace-name>` and install again.
4. Make a scratch git repo with one commit and one small file the task will touch:
   ```bash
   W=$S/work; mkdir -p $W && cd $W && git init -q && printf 'def add(a, b):\n    return a + b\n' > calc.py \
     && git add . && git -c user.name=t -c user.email=t@t commit -q -m init
   ```
   Spell every path out in full: a hook that guards file writes may refuse a relative path after `cd $VAR`.
5. One headless run whose task makes the plugin's hooks fire (a read and an edit fire Pre/PostToolUse; every run
   fires SessionStart, UserPromptSubmit, Stop and SessionEnd):
   ```bash
   cd $W && HOME=$H timeout 300 claude -p "Read calc.py, then add a sub function to it." --model haiku \
     --permission-mode acceptEdits --allowedTools Read,Edit,Write,Bash \
     --output-format stream-json --verbose < /dev/null > $S/run.jsonl 2>&1
   ```
   `< /dev/null` matters: without it the CLI waits for stdin.
6. Check, and quote each answer:
   - hooks fired: `grep -o '"hook_name":"[^"]*"' $S/run.jsonl | sort | uniq -c`
   - the hook's own output or refusal: `grep -o 'hook error[^"]*' $S/run.jsonl`
   - its files landed in the session's repo: `find $W -path '*/.git' -prune -o -newer $W/calc.py -type f -print`
     and in `$W/.git/` if it keeps state there
   - nothing landed in the plugin cache: `find $H/.claude/plugins/cache -newer $S/run.jsonl -type f`
     (empty is the pass)
   - git stays clean: `git -C $W status --porcelain --untracked-files=all` shows only the task's own file
7. Control run: switch the plugin off and run the same task in a second scratch repo. The plugin's files must
   NOT appear; if they do, something else (a hook in the repo, another plugin) made them, and step 6 proved nothing.
   ```bash
   HOME=$H claude plugin disable <plugin>@<marketplace-name>
   # same claude -p run in $S/work2, then the same checks: the plugin's file must be absent
   HOME=$H claude plugin enable <plugin>@<marketplace-name>
   ```
8. Report. Then delete the throwaway folder, or say where it is.

## Limits a single run has

- `-p` has no person to ask: a hook that answers `ask` is taken as a refusal. Say so instead of calling it broken.
- One run is one prompt. A hook that waits for several prompts (a grace period) will not fire; name it as not
  shown, and cover it by its own selftest.
- If the run is refused by a permission or approval prompt in your own session, do not retry around it: report
  it as not run and ask.

## Report

```
PLUGIN:   <name>@<marketplace>   (installed in a throwaway HOME: <path>)
RUN:      claude -p ... --model haiku   exit <code>
FIRED:    <hook events and counts>
FILES:    <where the plugin's files landed>   CACHE: clean | <stray files>
GIT:      clean | <stray paths>
CONTROL:  plugin off: <files absent | files still made (by what)>
NOT SHOWN:<hooks a one-prompt run cannot fire, and why>
VERDICT:  WORKS | BROKEN (<what>) | NOT RUN (<why>)
```

## Rules

- Never install into the owner's real HOME, and never edit their real `.mcp.json` or settings to test.
- Claim only what the run's output shows. A hook that did not appear in the log did not fire.

## When

Prove a Claude Code plugin works in a real session without touching the owner's own setup - a throwaway HOME, a local marketplace install, one headless run in a scratch git repo, then check which hooks fired, where their files landed and that git stays clean. Use whenever a plugin, its hooks or its marketplace entry changed and someone asks "does it really work", before telling anyone a plugin is ready, or when unit tests pass but nobody has seen the plugin run inside Claude Code.

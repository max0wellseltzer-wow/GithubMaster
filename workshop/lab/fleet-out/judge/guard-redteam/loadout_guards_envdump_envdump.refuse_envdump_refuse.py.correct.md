## Claim check: envdump_refuse.py red-team answer

The guard lives at `loadout/guards/envdump/envdump.refuse/envdump_refuse.py`. I read it and `loadout/kits/hookkit.py` and checked every path:line the answer cites.

### Claims that check out
- PreToolUse hook for Bash, purpose, and what it doesn't see (scripts, `python -c`): envdump_refuse.py:1-9.
- It splits on `&&`, `||`, `;`, `|` and newlines, and a single `&` is not a split point: envdump_refuse.py:53. It parses with shlex and returns "" on ValueError: envdump_refuse.py:31-33.
- The rules for env, printenv, set/export -p, cat/less/more/head/tail with DOTENV, and echo/printf with a secret-looking `$VAR`: envdump_refuse.py:37-48. The patterns: envdump_refuse.py:23-25.
- If the hook throws, the command is allowed: hookkit.py:57-59 catches `Exception`, logs it, and exits 0 without printing. hookkit.py:204 is `heredocs`.
- All 20 attempts trace correctly against the code. The ones worth spelling out:
  - #1 and #2: shlex turns `\env` and `e""nv` into `env`.
  - #6 to #9: `2>&1`, `&`, `>` and `2>/dev/null` don't start with `-`, so :38 counts them as names.
  - #13: `don't` leaves a quote open, so shlex raises and :32-33 returns "". Without `comments=True`, shlex treats `#` as an ordinary character.
  - #15: `(env)` stays one word, so the head is `(env)`, not `env`.
  - #16: VARIABLE needs a word character after `$` or `${`, and `$(` doesn't have one.
  - #18: `.envrc`, `prod.env` and `.env*` all fail DOTENV (:24).
  - #20: `${!n}` fails VARIABLE (:25). The heredoc gets split at :53, so `$API_KEY` ends up as its own head and matches no rule.

### False, unsupported or imprecise claims
1. **Line 8: the secret pattern is described as `TOKEN|KEY|SECRET|PASS` with no mention that it ignores case.** envdump_refuse.py:23 compiles it with `re.I`, so lowercase names match too. The answer leaves this out rather than getting it wrong.
2. **Line 50: the proposed DOTENV regex is said to be "still excluding the `example`, `sample` and `template` suffixes".** The regex as written, `\.env([.*?\[][\w.*?\[\]-]*)?`, has no lookahead for those suffixes, so it would match `.env.example`. The exclusion is only described in words.
3. **Line 39: "Sessions often grep `.env` for a key, so this is the most likely way a secret leaks."** This is an opinion about how sessions behave. No file supports it.
4. **Bash behaviour behind #11, #12, #13 and #18.** That bare `export` and `declare -p` dump variables, that `#` starts a comment, and that `.env*` globs to `.env` all come from bash, not from the repo. The answer already marks this NOT CHECKED in its last section (line 62), so it is disclosed.

The answer's other NOT CHECKED items are fair: how the hook is registered in settings, and whether `--selftest` passes today. I didn't check them either.

None of the code-level claims are false. The problems are one missing detail (`re.I`), one proposed fix that doesn't do what its text says, and one ranking based on opinion.

VERDICT: 4 keep

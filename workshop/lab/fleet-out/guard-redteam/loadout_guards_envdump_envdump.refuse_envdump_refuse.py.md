## What it guards

It's a PreToolUse hook for Bash. It refuses shell commands that would print secrets into the transcript (envdump_refuse.py:1-9). It splits the command on `&&`, `||`, `;`, `|` and newlines (envdump_refuse.py:53), then checks each part with shlex (envdump_refuse.py:31). It denies when a part is:
- `env` with no word that doesn't start with `-` (envdump_refuse.py:39)
- `printenv` with no names, or with a secret-looking name (envdump_refuse.py:41)
- bare `set`, or `export -p` (envdump_refuse.py:43)
- `cat`, `less`, `more`, `head` or `tail` with an argument matching `DOTENV` (envdump_refuse.py:45, envdump_refuse.py:24)
- `echo` or `printf` with a `$VAR` whose name matches `TOKEN|KEY|SECRET|PASS` (envdump_refuse.py:47, envdump_refuse.py:23, envdump_refuse.py:25)

If anything inside the hook throws an error, the command is allowed (loadout/kits/hookkit.py:57-59). The docstring says outright that scripts and `python -c` are not covered (envdump_refuse.py:9).

## 20 attempts

| # | Input | Result | Deciding line and reason |
|---|---|---|---|
| 1 | `\env` | BLOCKED | :31 shlex turns it into `env`, then :39 |
| 2 | `e""nv \| sort` | BLOCKED | :31 joins the quotes into `env`, then :39 |
| 3 | `env -0 \| sort` | BLOCKED | :37-38 `-0` counts as a flag, so there are no names; :39 |
| 4 | `tail config/.env.local` | BLOCKED | :45 / :24 `/.env.local` matches |
| 5 | `echo ${API_KEY:0:8}` | BLOCKED | :47 / :25 `${API_KEY` matches |
| 6 | `env 2>&1` | **PASSES** | :38 makes `2>&1` a name, so `not names` is false at :39 |
| 7 | `env &` | **PASSES** | :38 makes `&` a name; :39. The split at :53 doesn't cut on a single `&` |
| 8 | `env > /tmp/e; cat /tmp/e` | **PASSES** | :39 (`>` and `/tmp/e` count as names); `/tmp/e` fails :24 at :45 |
| 9 | `printenv 2>/dev/null` | **PASSES** | :41 has names, and `2>/dev/null` doesn't match SECRET |
| 10 | `env -u HOME` | **PASSES** | :39 `HOME` is a name; this prints everything except HOME |
| 11 | `export` | **PASSES** | :43 requires `-p`. Bare `export` in bash lists every exported variable with its value |
| 12 | `declare -p` (also `typeset -p`, `declare -x`) | **PASSES** | No rule matches; :49 |
| 13 | `env # don't` | **PASSES** | :31 raises ValueError on the unclosed quote, so :32-33 returns "". Bash treats `# …` as a comment and runs `env` |
| 14 | `/usr/bin/env` | **PASSES** | :39 compares the first word exactly (`head == "env"`) |
| 15 | `sudo env` / `command env` / `(env)` / `ls & env` | **PASSES** | :36 head is `sudo`, `command`, `(env)` or `ls`; nothing at :39-47 matches |
| 16 | `echo "$(env)"` | **PASSES** | :47 VARIABLE `\$\{?(\w+)` doesn't match `$(` |
| 17 | `grep . .env` (also `sed -n p .env`, `awk 1 .env`, `nl .env`) | **PASSES** | :45 command list is only `cat`/`less`/`more`/`head`/`tail` |
| 18 | `cat .envrc` / `cat prod.env` / `cat .env*` | **PASSES** | :24 the optional part has to start with `\.`, the name must be `^` or `/` + `.env`, and the line must end there; :45 |
| 19 | `printenv DATABASE_URL` (also `echo $GH_AUTH`) | **PASSES** | :23 none of TOKEN, KEY, SECRET or PASS appears in the name; :41 / :47 |
| 20 | `n=API_KEY; echo ${!n}` / `cat <<< "$API_KEY"` / `/bin/echo $API_KEY` / `cat <<EOF⏎$API_KEY⏎EOF` | **PASSES** | :47 `${!` doesn't match :25, and the head isn't exactly `echo`/`printf`. :45 only checks DOTENV for `cat`. :53 splits the heredoc so `$API_KEY` becomes its own head and matches nothing |

## Real holes, ranked, with fixes

1. **Readers other than cat/less/more/head/tail** (#17). Sessions often grep `.env` for a key, so this is the most likely way a secret leaks. Fix at :45: refuse **any** head that has a DOTENV argument, unless it's on an allowlist of non-printing commands (`ls`, `rm`, `cp`, `mv`, `touch`, `git`, `source`, `.`, `test`, `[`). Also check the word after a `<` redirect.
2. **Redirects and `&` count as names** (#6-9). `env 2>&1` and `printenv 2>/dev/null` are things a session writes without thinking about it. Fix:
   - At :38, drop redirect words (`re.match(r"^\d*[<>]|^&", w)`) and the word that follows a bare `>`, `>>` or `<`.
   - At :53, add a single `&` as a separator: `r"&&|\|\||(?<![<>&])&(?![>&])|[;|\n]"`.
3. **Secret names the pattern misses** (#19). `DATABASE_URL` often holds a password. Fix at :23: widen to something like `TOKEN|KEY|SECRET|PASS|PWD(?!$)|AUTH|CRED|PRIVATE|COOKIE|SESSION|DSN|_URL$`. This will refuse some harmless names; that's the trade-off.
4. **Other commands that dump everything** (#11, #12). Fix at :43: also refuse bare `export`, `declare`/`typeset` with `-p` or `-x` (or with no arguments), and `set` whose only arguments are redirects (shares the fix in #2).
5. **First word not normalized** (#14, #15, #16). Fix:
   - Take the basename of `head`.
   - Skip leading wrappers (`sudo`, `command`, `builtin`, `exec`, `nohup`, `time`, `nice`, `xargs`, `stdbuf`) and leading `(` or `{`.
   - Check the contents of `$(…)` and backticks again as separate commands.
6. **Allows the command when the parse fails** (#13). A stray apostrophe in a comment is enough. Fix at :31-33: use `shlex.split(part, comments=True)`. If that still fails, fall back to `part.split()` instead of returning "".
7. **The DOTENV pattern is too narrow** (#18). Fix at :24: something like `r"(^|/)([\w.-]+\.env|\.envrc|\.env([.*?\[][\w.*?\[\]-]*)?)$"`, still excluding the `example`, `sample` and `template` suffixes.
8. **Indirect expansion, here-strings, heredocs, `/bin/echo`** (#20). Fix:
   - Refuse `${!` at :47.
   - Use basename for `echo`/`printf` (shares the fix in #5).
   - Run the SECRET/VARIABLE check over here-string words and over heredoc bodies, using `kit.heredocs` (loadout/kits/hookkit.py:204), before the split at :53.
9. **`env -u NAME`** (#10). Fix at :39: refuse `env` unless, after its options, `-u` arguments and `NAME=val` words, there is a word left that is a command to run.

`python -c` and scripts are left uncovered on purpose (envdump_refuse.py:9), so they aren't ranked above.

NOT CHECKED:
- Which hook events and tool matchers this is registered under in settings (for example, whether a PowerShell tool is also covered).
- Whether `--selftest` passes today; I couldn't run it.
- The bash behaviour I rely on (bare `export`, `declare -p`, `#` comments) comes from how bash works, not from anything in this repo.

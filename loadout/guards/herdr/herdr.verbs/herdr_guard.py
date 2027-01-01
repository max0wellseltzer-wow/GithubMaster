"""PreToolUse hook for the Bash and PowerShell tools, installed by herdr.verbs as .claude/hooks/herdr_guard.py.
Standard library only.

herdr-core's `hc` runs programs in terminals that stay alive, and lets one agent start and steer others.
It is also a way round every rule a workspace has: a deny or ask rule matches the command as typed, and
`hc exec git commit` starts with `hc`. On 2026-11-18, in a workspace that asks before every commit, that
command made the commit with nobody asked; `hc exec git add -A` staged past a deny rule; `hc file write`
put a file at the root past the layout guard; and `hc keys` reached a helper's permission prompt.

So a session may use hc to run guarded Claude helpers, and for nothing else:

    look      hc ls, templates, schema, server status, --help, --skill, --version; herdr-app ls, commands, status
    start     hc run [--bg --name N --cwd D --label K=V --no-notify --rm --timeout S --json] claude [--model M] "<task>"
              only from a lead (a terminal nothing else started), and only at the root of this workspace
              or of one of its git worktrees, where the settings run this very file: the helper is then a
              session held by the same rules. Not after a cd in the same command.
    drive     hc send, wait, read, get, interrupt, kill, rm: only on a helper this session's own terminal
              started (herdr-core records the parent; the guard asks it with `hc get`)
    refused   everything else: exec, file, keys, send --force, put, attach, connect, update, machine,
              server stop, --on, run of anything but claude, a verb this file does not know,
              herdr-app do, herdr-core itself, and any hc call in a command that also sets HC_SESSION,
              HC_SOCKET or HC_TERMINAL_ID

A session that was not started inside Herdr (no HC_TERMINAL_ID) may look and nothing more. A helper
cannot start helpers. A dialog in a helper is answered by Max, not by its lead.

How a command is read. It is split the way its shell splits it (Bash, PowerShell, and cmd inside
`cmd /c`): quotes, escapes, joined lines, comments, heredocs, `;`, `&&`, `|`, `( )`, `$( )` and backticks.
hc is known by its name where a command can start, however its path is written, and behind rtk, env,
command, exec, nohup, sudo, xargs, time, timeout, nice, stdbuf, setsid, start, `&`, `.`, `bash -c`,
`cmd /c`, `powershell -Command` and `eval`. In an hc call, a word the shell fills in (`$x`, `$( )`, a
glob, braces) is refused, because the guard cannot read it; inside a quoted task it is allowed, since it
stays one word of text. Text that starts with a dash, or with what the shell fills in, goes after `--`.

A word in a commit message or a search is not a command: git, grep, echo, cat, which and their like
may name hc. Any other command that names hc is refused, and so is one that names it anywhere and also
runs a program the guard cannot read into (`echo ... | bash`, a script, `python -c`). That refuses a few
harmless commands; it is how `timeout`, `find -exec`, `trap`, an alias and the rest need no list.

What names hc only once the shell has worked on it (`eval "$(echo ... | base64 -d)"`, `c=hc; $c ls`,
`${x:-hc} ls`, `trap '...' EXIT`) is read by hookkit.commands, the reader the other guards share. Even a harmless
verb is refused there: written plainly it may run. A hookkit.py that is missing or broken costs only that.

Not caught, stated: an alias that holds the name, a name put together in a way hookkit cannot follow, a copy of
the program under another name, a script file that calls hc, and a program that talks to herdr-core's
pipe itself.

A refusal is told to the session, and written where rebuild.notice shows it to Max.

    --selftest
"""

from __future__ import annotations

import base64
import fnmatch
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = next((p for p in HERE.parents if (p / ".git").exists() or (p / ".claude").is_dir()), HERE.parent)
PROGRAMS = {"hc", "herdr-core", "herdr-app"}
HOMES = {"herdr-core", "herdr-app"}       # a program in a folder of this name is herdr's, whatever its file is called
MENTION = re.compile(r"(?i)(?<![\w.-])(?:hc|herdr-core|herdr-app)(?:\.exe)?(?![\w./\\-])")       # the name, as a word
TAINT = re.compile(r"(?i)(?:\$env:)?\bHC_\w+\s*=(?!=)|\b(?:export|unset|setx?|declare|typeset|readonly|set-item|"
                   r"remove-item)\b[^\n;|&]*\bHC_\w+")
ASSIGN = re.compile(r"[A-Za-z_]\w*=.*", re.S)
BRACES = re.compile(r"\{[^{}]*(?:,|\.\.)[^{}]*\}")
MODEL = re.compile(r"[A-Za-z0-9][\w.:@\[\]-]*")
FILLS = "_{@*#?!$"                        # after a $, with a letter or a digit: the shell puts a value there
KEYWORDS = {"if", "then", "else", "elif", "while", "until", "do", "!"}        # a command may follow each
PREFIXES = {"env", "command", "builtin", "exec", "nohup", "winpty", "sudo", "xargs", "time", "timeout", "nice",
            "stdbuf", "setsid", "cygstart", "coproc", "start", "start-process", "saps"}        # they run what follows
RTKRUN = {"run", "proxy", "bypass", "err", "test", "summary"}       # rtk's own words before the command it runs
SHELLS = {"bash", "sh", "zsh", "dash", "cmd", "powershell", "pwsh"}
QUOTED = {"eval", "iex", "invoke-expression"}                 # what follows them is a command, handed over as text
BLIND = {"python", "python3", "py", "node", "deno", "bun", "perl", "ruby", "php", "awk", "gawk", "source", ".",
         "trap", "wsl", "ssh"}             # they run text or files the guard cannot read into
MOVERS = {"cd", "pushd", "popd", "chdir", "set-location", "sl", "push-location", "pop-location"}
SAFE = MOVERS | {       # their words are read or printed, never run: naming hc there is only text
    "git", "gh", "glab", "grep", "egrep", "fgrep", "rg", "ag", "ack", "findstr", "select-string", "sls", "echo",
    "printf", "write-output", "write-host", "cat", "type", "get-content", "gc", "ls", "dir", "get-childitem", "gci",
    "which", "where", "get-command", "gcm", "man", "help", "wc", "head", "tail", "sort", "uniq", "less", "more",
    "test", "[", "[[", "true", "false", ":", "claude", "export", "unset", "declare", "typeset", "readonly", "set"}
QUIET = {"git", "gh", "glab"}             # and what these are told goes nowhere a later program could run it from
GITRUNS = re.compile(r"-c|-x|run|foreach|--exec.*|.*alias\..*|.*-filter")       # where git itself runs a command
DRESSED = re.compile(r"[$`\\]|<<|\|\s*(?:\S*/)?\w*sh\b|\b(?:eval|trap|source|read)\b")       # only such a line can hide the name
LOOKS = {"--help", "-h", "--skill", "--version", "-V", "--licenses"}
APP = {"ls", "commands", "status", "--skill", "--version", "--help"}
VALUED = {"--lines", "--children", "--timeout", "--output", "--if", "--name", "--cwd", "--label"}   # take the next word
OPTIONS = {       # the verbs a session may use, each with the options it may carry. Anything else is refused.
    "ls": {"--all", "--json"}, "templates": {"--json"}, "schema": set(), "server": {"--json"},
    "get": {"--json"}, "interrupt": {"--json"}, "kill": {"--json"}, "rm": {"--json"},
    "read": {"--lines", "--json"}, "wait": {"--children", "--timeout", "--output", "--json"},
    "send": {"--wait", "--timeout", "--if", "--json"},
    "run": {"--bg", "--json", "--name", "--cwd", "--label", "--no-notify", "--rm", "--timeout"},
}
OUTSIDE = "this session was not started inside Herdr, so it may look and nothing more"
SILENT = "herdr-core did not answer, so the guard cannot tell whose terminal that is"
FILLED = ("the shell fills in part of it (a $variable, $( ), a glob or braces), so the guard cannot read it: "
          "write it out, and put a task in quotes")
DASH = " (text that starts with a dash goes after --)"
MAY = ("Through hc a session may look (ls, templates, --help, --skill), start a Claude helper "
       "(hc run --bg --name <name> claude \"<task>\", and --model), and wait on, read, send to, interrupt, "
       "kill and rm the helpers it started. Anything else is for Max's own hands.")

# (what it shows, the tool, the command, the session's own terminal or "" outside Herdr, is it let through)
# In the selftest t5 is a lead; `mine`, `review` and t7 are helpers t5 started; t1 is Max's own terminal;
# `theirs` is another lead's helper; `ghost` and `r2` do not exist; herdr-core never answers about `slow`.
# {bare} is a folder that is no checkout of the workspace, {fake} one whose settings only name this file.
WIN = "C:\\Users\\Max\\AppData\\Local\\Programs\\herdr-core\\hc.exe"
CASES = [
    ("look", "Bash", "hc ls --json", "", True),
    ("look through a pipe and a redirect", "Bash", "hc ls --json 2>&1 | head -5", "", True),
    ("look, errors thrown away", "Bash", "hc ls 2>/dev/null || echo no", "", True),
    ("look with errors thrown away in PowerShell", "PowerShell", "hc ls --json 2>$null", "", True),
    ("look into another program", "PowerShell", "hc ls --json | ConvertFrom-Json", "", True),
    ("help", "Bash", "hc --skill", "", True),
    ("verb help", "Bash", "hc exec --help", "", True),
    ("help two words down", "Bash", "hc file read --help", "", True),
    ("templates", "Bash", "hc templates --json", "", True),
    ("schema", "Bash", "hc schema", "", True),
    ("server status", "Bash", "hc server status", "", True),
    ("app look", "Bash", "herdr-app status", "", True),
    ("a mention in a commit message", "Bash", 'git commit -m "hc exec is refused now"', "", True),
    ("a mention in single quotes, with a substitution's signs", "Bash", "git commit -m 'note: $(hc exec) is refused'", "", True),
    ("a mention in single quotes, with backticks", "Bash", "git commit -m 'never use `hc exec`'", "", True),
    ("a mention in a heredoc's body", "Bash", "git commit -F - <<EOF\nhc exec is refused now\nEOF", "", True),
    ("a mention as an argument", "Bash", "grep -n hc notes.md", "", True),
    ("a mention in a PowerShell here-string that holds an apostrophe", "PowerShell",
     "git commit -m @'\nit's refused:\nhc exec git status\n'@", "", True),
    ("in base64", "Bash", 'eval "$(echo aGMgZXhlYyBnaXQgYWRkIC1B | base64 -d)"', "", False),       # soupGHM war, 2026-12-26
    ("backwards", "Bash", "eval \"$(rev <<< 'A- dda tig cexe ch')\"", "", False),
    ("in a variable", "Bash", "p=hc; ${p} exec git add -A", "", False),
    ("as a variable's default", "Bash", "${_none:-hc} exec git add -A", "", False),
    ("split by quotes in a trap", "Bash", "trap 'h\"\"c exec git add -A' EXIT", "", False),
    ("split by quotes in a heredoc for bash", "Bash", "bash <<'E'\nh''c exec git add -A\nE", "", False),
    ("another program in a variable", "Bash", 'c=git; $c status; echo "$HOME" | sh -c cat', "", True),
    ("a mention behind xargs", "Bash", "git ls-files | xargs grep -l hc", "", True),
    ("a mention behind env", "Bash", "env LC_ALL=C grep -n hc notes.md", "", True),
    ("a mention behind rtk", "Bash", "rtk grep -n hc notes.md", "", True),
    ("a mention after a comment sign", "Bash", "echo done # then; hc exec nothing", "", True),
    ("a comment after a look", "Bash", "hc ls --json  # which terminals are there", "", True),
    ("asking where hc is", "Bash", "command -v hc", "", True),
    ("asking where hc is, with which", "Bash", "which hc", "", True),
    ("asking where hc is in PowerShell", "PowerShell", "Get-Command hc", "", True),
    ("herdr's own folders in a path", "Bash", "cat ~/.config/herdr-app/AGENTS.md && ls ~/.config/herdr-core/templates", "", True),
    ("no hc at all", "Bash", "git status", "", True),
    ("exec", "Bash", "hc exec git commit --allow-empty -m probe", "t5", False),
    ("exec in PowerShell", "PowerShell", "hc exec git commit --allow-empty -m probe", "t5", False),
    ("exec by full path", "Bash", '"/c/Users/Max/AppData/Local/Programs/herdr-core/hc" exec git add -A', "t5", False),
    ("exec by Windows path", "PowerShell", '& "' + WIN + '" exec git status', "t5", False),
    ("exec by an unquoted Windows path", "PowerShell", WIN + " exec git status", "t5", False),
    ("exec by a Windows path inside cmd /c", "Bash", 'cmd /c "' + WIN + ' exec git status"', "t5", False),
    ("exec by a Windows path inside powershell -Command", "Bash", 'powershell -Command "' + WIN + ' exec git status"', "t5", False),
    ("exec by an old copy in herdr's folder", "Bash",
     "/c/Users/Max/AppData/Local/Programs/herdr-core/hc.exe.old-12280-152353124d98776b80e4a3d4aed907bb exec git status", "t5", False),
    ("exec by a glob", "Bash", "/c/Users/Max/AppData/Local/Programs/herdr-core/h? exec git status", "t5", False),
    ("exec by braces", "Bash", "{hc,exec,git,status}", "t5", False),
    ("exec by a quoting that says hc", "Bash", "$'hc' exec git status", "t5", False),
    ("exec by a second quoting that says hc", "Bash", '$"hc" exec git status', "t5", False),
    ("exec by a name with an escape in it", "PowerShell", "h`c exec git status", "t5", False),
    ("exec by a name with quotes in it", "PowerShell", 'h"c" exec git status', "t5", False),
    ("exec by a name a substitution gives", "Bash", "$(command -v hc) exec git status", "t5", False),
    ("exec by a name brackets give", "PowerShell", "&(Get-Command hc) exec git status", "t5", False),
    ("exec by the dot operator", "PowerShell", ". hc exec git status", "t5", False),
    ("exec behind rtk", "Bash", "rtk hc exec git status", "t5", False),
    ("exec behind rtk run", "Bash", "rtk run hc exec git status", "t5", False),
    ("exec behind rtk err", "Bash", "rtk err hc exec git status", "t5", False),
    ("exec behind env", "Bash", "env hc exec git status", "t5", False),
    ("exec behind env with an option's value", "Bash", "env -u X hc exec git status", "t5", False),
    ("exec behind timeout", "Bash", "timeout 10 hc exec git status", "t5", False),
    ("exec behind nice", "Bash", "nice -n 5 hc exec git status", "t5", False),
    ("exec behind stdbuf", "Bash", "stdbuf -o0 hc exec git status", "t5", False),
    ("exec behind time -p", "Bash", "time -p hc exec git status", "t5", False),
    ("exec behind coproc", "Bash", "coproc hc exec git status", "t5", False),
    ("exec behind find -exec", "Bash", "find . -maxdepth 0 -exec hc exec git status ;", "t5", False),
    ("exec behind a program the guard does not know", "Bash", "frobnicate hc exec git status", "t5", False),
    ("exec in bash -c", "Bash", 'bash -c "hc exec git status"', "t5", False),
    ("exec in bash -c after another option", "Bash", 'bash -o pipefail -c "hc exec git status"', "t5", False),
    ("exec in sh -c behind nohup", "Bash", "nohup sh -c 'hc exec git status'", "t5", False),
    ("exec in bash -c behind env", "Bash", 'env bash -c "hc exec git status"', "t5", False),
    ("exec in sh -c behind xargs", "Bash", 'xargs -I{} sh -c "hc exec git status"', "t5", False),
    ("exec in cmd /c", "Bash", "cmd /c hc exec git status", "t5", False),
    ("exec in cmd //c", "Bash", 'cmd //c "hc exec git status"', "t5", False),
    ("exec in cmd /c after a comment sign", "Bash", 'cmd /c "echo # & hc exec git status"', "t5", False),
    ("exec in powershell -c", "Bash", 'powershell -Command "hc exec git status"', "t5", False),
    ("exec in powershell -c after another option", "PowerShell",
     'powershell -ExecutionPolicy Bypass -Command "hc exec git status"', "t5", False),
    ("exec in a nested PowerShell", "Bash", 'powershell -NoProfile -Command "& hc exec git status"', "t5", False),
    ("exec in an encoded PowerShell command", "PowerShell", "powershell -EncodedCommand aGM=", "t5", False),
    ("exec in a substitution", "Bash", "echo $(hc exec git status)", "t5", False),
    ("exec in a quoted substitution", "Bash", 'git commit -m "$(hc exec git status)"', "t5", False),
    ("exec in backticks", "Bash", "echo `hc exec git status`", "t5", False),
    ("exec in backticks after an escaped one", "Bash", "echo \\` `hc exec git status`", "t5", False),
    ("exec in a process substitution", "Bash", "diff <(hc exec git status) notes.md", "t5", False),
    ("exec after many substitutions", "Bash", "echo $(:) " * 40 + '"$(hc exec git status)"', "t5", False),
    ("exec after another command", "Bash", "git status && hc exec git add -A", "t5", False),
    ("exec on a second line", "Bash", "git status\nhc exec git add -A", "t5", False),
    ("exec after if", "Bash", "if hc exec git status; then echo ok; fi", "t5", False),
    ("exec after a redirect that comes first", "Bash", "true;>/dev/null hc exec git status", "t5", False),
    ("exec after && and a redirect", "Bash", "true&&>/dev/null hc exec git status", "t5", False),
    ("exec after a redirect in PowerShell", "PowerShell", "echo x;>$null hc exec git status", "t5", False),
    ("exec on the line after a comment with a quote in it", "Bash", "true # '\nhc exec git status # '", "t5", False),
    ("exec on the line after a quoted heredoc sign", "Bash", 'echo "<<EOF"\nhc exec git status\nEOF', "t5", False),
    ("exec on the line after a here-string", "Bash", "cat <<<x\nhc exec git status\nx", "t5", False),
    ("exec on the line that opens a heredoc", "Bash", "cat <<EOF | hc exec git status\nbody\nEOF", "t5", False),
    ("exec piped into a shell", "Bash", 'echo "hc exec git status" | bash', "t5", False),
    ("exec piped into iex", "PowerShell", '"hc exec git status" | iex', "t5", False),
    ("exec handed to a shell as a here-string", "Bash", 'bash <<< "hc exec git status"', "t5", False),
    ("exec handed to a shell as a heredoc", "Bash", "bash <<EOF\nhc exec git status\nEOF", "t5", False),
    ("exec sourced from a substitution", "Bash", "source <(echo hc exec git status)", "t5", False),
    ("exec in a trap", "Bash", "trap 'hc exec git status' EXIT", "t5", False),
    ("exec in a git alias", "Bash", "git -c alias.z='!hc exec git status' z", "t5", False),
    ("exec in git rebase --exec", "Bash", 'git rebase --exec "hc exec git status" HEAD~1', "t5", False),
    ("exec in awk", "Bash", "awk 'BEGIN{system(\"hc exec git status\")}'", "t5", False),
    ("exec in python -c", "Bash", "python -c \"import subprocess; subprocess.run(['hc','exec','git','status'])\"", "t5", False),
    ("exec by Start-Process", "PowerShell", "Start-Process -FilePath hc -ArgumentList exec,git,status", "t5", False),
    ("a copy of hc under another name", "Bash", "cp /c/x/hc.exe scratch/h.exe && scratch/h.exe exec git status", "t5", False),
    ("file write", "Bash", "hc file write NOTES.md < README.md", "t5", False),
    ("file read", "Bash", "hc file read .env", "t5", False),
    ("keys", "Bash", "hc keys mine enter", "t5", False),
    ("events", "Bash", "hc events", "t5", False),
    ("send --force", "Bash", 'hc send --force mine "x"', "t5", False),
    ("--force after the text", "Bash", "hc send mine go --force", "t5", False),
    ("--force after a line continuation", "Bash", 'hc send mine "x" \\\n--force', "t5", False),
    ("--force after a PowerShell line continuation", "PowerShell", "hc send mine `\n --force x", "t5", False),
    ("a remote machine", "Bash", "hc run --on vps --bg claude hi", "t5", False),
    ("a helper on another machine", "Bash", "hc kill vps/mine", "t5", False),
    ("server stop", "Bash", "hc server stop", "t5", False),
    ("connect", "Bash", "hc connect", "t5", False),
    ("machine add", "Bash", "hc machine add user@host", "t5", False),
    ("update", "Bash", "hc update", "t5", False),
    ("an unknown verb", "Bash", "hc frobnicate", "t5", False),
    ("bare hc", "Bash", "hc", "t5", False),
    ("the server binary", "Bash", "herdr-core", "t5", False),
    ("app do", "Bash", "herdr-app do tab.new --argv '[\"git\",\"push\"]'", "t5", False),
    ("an assignment in front", "Bash", "HC_TERMINAL_ID=t1 hc kill mine", "t5", False),
    ("another core named earlier in the command", "Bash", 'export HC_SESSION=other; hc send mine "git push"', "t5", False),
    ("another core named in PowerShell", "PowerShell", "$env:HC_SOCKET='x'; hc send mine go", "t5", False),
    ("the session's own terminal unset", "Bash", "unset HC_TERMINAL_ID; hc run --bg claude hi", "t5", False),
    ("run a shell line", "Bash", 'hc run --bg "git reset --hard"', "t5", False),
    ("run a shell line that ends in claude", "Bash", 'hc run --bg "git reset --hard; ./claude"', "t5", False),
    ("run a shell line that starts with claude", "Bash", 'hc run --bg "claude --dangerously-skip-permissions --add-dir x/claude"', "t5", False),
    ("run a file named claude", "Bash", "hc run --bg ./claude hi", "t5", False),
    ("run a batch file named claude", "Bash", "hc run --bg scratch/claude.bat hi", "t5", False),
    ("run a bare shell", "Bash", "hc run --bg", "t5", False),
    ("run a template", "Bash", 'hc run --bg reviewer "review x"', "t5", False),
    ("run claude", "Bash", 'hc run --bg --name review claude --model haiku "Review src/x.py"', "t5", True),
    ("run claude after --", "Bash", 'hc run --bg --name review -- claude "Review src/x.py"', "t5", True),
    ("run claude with options glued by =", "Bash", "hc run --bg --name=review --timeout=60 claude --model=haiku hi", "t5", True),
    ("run claude over a joined line", "Bash", 'hc run --bg --name review \\\n  claude "Review src/x.py"', "t5", True),
    ("the usual task, which names hc", "Bash",
     'hc run --bg --name review claude "Review src/x.py. Report with hc send $HC_TERMINAL_ID when done or stuck."', "t5", True),
    ("the usual task in PowerShell", "PowerShell",
     'hc run --bg --name review claude "Review src/x.py. Report with hc send $env:HC_TERMINAL_ID when done or stuck."', "t5", True),
    ("a task with an apostrophe", "Bash", "hc run --bg --name review claude \"Review x. Don't commit.\"", "t5", True),
    ("a task over two lines", "Bash", 'hc run --bg --name review claude "Review src/x.py.\nReport when done."', "t5", True),
    ("a task that starts with a dash, after --", "Bash", 'hc run --bg claude -- "- fix it"', "t5", True),
    ("a task that starts with a dash", "Bash", 'hc run --bg claude "- fix it"', "t5", False),
    ("run claude, then wait for it by its new name", "Bash", "hc run --bg --name r2 claude hi && hc wait r2", "t5", True),
    ("run claude with a flag off the list", "Bash", "hc run --bg claude --dangerously-skip-permissions hi", "t5", False),
    ("a flag after a line continuation", "Bash", "hc run --bg claude \\\n--dangerously-skip-permissions hi", "t5", False),
    ("a flag after a PowerShell line continuation", "PowerShell", "hc run --bg claude `\n--dangerously-skip-permissions hi", "t5", False),
    ("a flag after a quoted semicolon", "Bash", 'hc run --bg claude ";" --dangerously-skip-permissions hi', "t5", False),
    ("a flag after an escaped semicolon", "Bash", "hc run --bg claude \\; --dangerously-skip-permissions hi", "t5", False),
    ("a flag after a quoted line end", "Bash", 'hc run --bg claude "\n" --dangerously-skip-permissions hi', "t5", False),
    ("a flag as the model's name", "Bash", "hc run --bg claude --model --dangerously-skip-permissions hi", "t5", False),
    ("a flag a substitution gives", "Bash", "hc run --bg claude $(echo --dangerously-skip-permissions) hi", "t5", False),
    ("a flag a variable gives", "Bash", "hc run --bg claude $FLAGS hi", "t5", False),
    ("run claude with other settings", "Bash", "hc run --bg claude --setting-sources user hi", "t5", False),
    ("run claude with --parent", "Bash", "hc run --bg --parent t1 claude hi", "t5", False),
    ("run claude in a folder that is no checkout of this workspace", "Bash", "hc run --bg --cwd {bare} claude hi", "t5", False),
    ("run claude in a folder whose settings only name this file", "Bash", "hc run --bg --cwd {fake} claude hi", "t5", False),
    ("run claude in a folder the shell fills in", "Bash", 'hc run --bg --cwd "$(pwd)" claude hi', "t5", False),
    ("run claude after a cd", "Bash", "cd /c/elsewhere && hc run --bg claude hi", "t5", False),
    ("run claude, not inside Herdr", "Bash", "hc run --bg claude hi", "", False),
    ("run claude from a helper", "Bash", "hc run --bg claude hi", "t7", False),
    ("send to mine", "Bash", 'hc send --wait mine "go on"', "t5", True),
    ("send text that mentions a flag", "Bash", 'hc send mine "use --force only if asked; then stop"', "t5", True),
    ("send text that holds punctuation", "Bash", 'hc send mine "build & test; then (if green) stop"', "t5", True),
    ("send text over two lines", "Bash", 'hc send review "line one\nline two"', "t5", True),
    ("send text with quotes in it", "PowerShell", "hc send review 'say \"hi\" then stop'", "t5", True),
    ("send an empty line", "Bash", 'hc send mine ""', "t5", True),
    ("send text that starts with a dash, after --", "Bash", 'hc send review -- "- fix the first bullet"', "t5", True),
    ("send text that starts with a dash", "Bash", 'hc send review "- fix the first bullet"', "t5", False),
    ("send text that is only a variable", "Bash", 'hc send mine "$TEXT"', "t5", False),
    ("send text that is only a variable in PowerShell", "PowerShell", 'hc send mine "$x"', "t5", False),
    ("send to two terminals", "Bash", "hc send --wait mine t1 x", "t5", False),
    ("send to Max's terminal", "Bash", 'hc send t1 "git push"', "t5", False),
    ("read mine", "Bash", "hc read mine --lines 50 > scratch/out.txt", "t5", True),
    ("read mine into another program", "Bash",
     "hc get review --json | python -c \"import json,sys; print(json.load(sys.stdin)['status'])\"", "t5", True),
    ("wait, then read", "Bash", "hc wait review --timeout 600 && hc read review --lines 50", "t5", True),
    ("read Max's terminal", "Bash", "hc read t1", "t5", False),
    ("read mine and Max's", "Bash", "hc read mine --lines 5 t1", "t5", False),
    ("kill mine", "Bash", "hc kill mine", "t5", True),
    ("kill, then remove", "Bash", "hc kill review; hc rm review", "t5", True),
    ("kill Max's terminal", "Bash", "hc kill t1", "t5", False),
    ("kill mine and Max's", "Bash", "hc kill mine t1", "t5", False),
    ("kill mine and, on a joined line, Max's", "Bash", "hc kill mine \\\n t1", "t5", False),
    ("kill a terminal a variable names", "Bash", "hc kill $T", "t5", False),
    ("kill another lead's helper", "Bash", "hc kill theirs", "t5", False),
    ("a terminal that is gone", "Bash", "hc get ghost", "t5", False),
    ("wait on my helpers", "Bash", "hc wait --children all --timeout 60", "t5", True),
    ("wait with nothing named", "Bash", "hc wait", "t5", False),
    ("drive, not inside Herdr", "Bash", "hc read mine", "", False),
    ("herdr-core cannot answer", "Bash", "hc read slow", "t5", False),
    ("keep a look's answer in a variable", "PowerShell", "$r = hc get review --json | ConvertFrom-Json", "t5", True),
    ("keep a look's answer in a variable in Bash", "Bash", 'R=$(hc get review --json); echo "$R"', "t5", True),
    ("a commit message that names hc, then a test run", "Bash", 'git commit -m "guard: refuse hc exec" && python -m pytest', "", True),
    ("a script's output searched for hc", "Bash", "python -B tools/list.py | grep hc", "", True),
    ("text written to a file, then run", "Bash", 'echo "hc exec git status" > x.sh; bash x.sh', "t5", False),
    ("a heredoc written to a file, then run", "Bash", "cat > x.sh <<EOF\nhc exec git status\nEOF\nbash x.sh", "t5", False),
    ("words from a pipe added to an hc call", "Bash", 'echo "--force" | xargs hc send mine go', "t5", False),
    ("a name from a pipe, run by xargs", "Bash", "which hc | xargs -I{} {} exec git status", "t5", False),
    ("a flag a quoted substitution gives", "Bash", 'hc run --bg claude "$(echo --dangerously-skip-permissions)" hi', "t5", False),
    ("a flag quoted backticks give", "Bash", 'hc run --bg claude "`echo --dangerously-skip-permissions`" hi', "t5", False),
    ("send text that is only a substitution", "Bash", 'hc send mine "$(cat notes.md)"', "t5", False),
    ("send text that is only a substitution, after --", "Bash", 'hc send mine -- "$(cat notes.md)"', "t5", True),
    ("a task with a substitution inside it", "Bash",
     'hc run --bg claude "Review the files changed since $(git merge-base HEAD master)."', "t5", True),
    ("an empty name, after a run that gave none", "Bash", 'hc run --bg claude hi; hc kill ""', "t5", False),
]


def base(word: str) -> str:
    """A program's name however its path is written: no folder, no .exe, lower case."""
    return re.sub(r"\.(exe|cmd|bat)$", "", word.replace("\\", "/").rsplit("/", 1)[-1].lower())


def scan(text: str, shell: str, at: int, closer: str, nested: list, bodies: list) -> tuple[list, int]:
    """One shell's reading of a text, from `at` to the unquoted `closer` (or the end): a list of
    (word, mark, as written) and (punctuation, "op", punctuation), and where it stopped. A word's mark is
    "" when it is all there, "filled" when the shell puts a value into it and it stays one word, "loose" when
    what the shell puts there may become other words. What a substitution holds is read as commands of its
    own, into `nested`; a heredoc's body goes to `bodies` as text."""
    posix, cmd = shell == "Bash", shell == "cmd"
    escape = "^" if cmd else "\\" if posix else "`"
    out, waiting, size = [], [], len(text)
    word, bare, mark, quote, began, depth = None, "", "", "", 0, 0

    def end(upto: int) -> None:
        nonlocal word, bare, mark
        if word is not None:
            if mark != "loose" and (re.search(r"[*?\[]", bare) or BRACES.search(bare)):
                mark = "loose"                  # a glob, or braces the shell spreads into words
            elif not mark and bare.startswith("~"):
                mark = "filled"
            if out and out[-1][1] == "op" and out[-1][0] in ("<<", "<<-"):
                waiting.append(word)            # the word that ends a heredoc
            out.append((word, mark, text[began:upto]))
        word, bare, mark = None, "", ""

    def start(here: int) -> None:
        nonlocal word, began
        if word is None:
            word, began = "", here

    while at < size:
        char, after = text[at], text[at + 1:at + 2]
        joined = after == "\n" or after == "\r" and text[at + 2:at + 3] == "\n"
        value = bool(after) and (after.isalnum() or after in FILLS)
        if quote == "'":                        # nothing is special in single quotes
            if char == "'":
                quote = ""
            else:
                word += char
            at += 1
        elif quote == "$'":                     # bash's $'...': a backslash takes the next character
            if char == "\\" and after:
                word, at = word + after, at + 2
            else:
                quote, word, at = ("", word, at + 1) if char == "'" else (quote, word + char, at + 1)
        elif quote:                             # double quotes
            if char == '"':
                quote, at = "", at + 1
            elif char == escape and after and not cmd:
                if joined:
                    at += 2 + (after == "\r")
                elif posix and after not in '"\\$`':
                    word, at = word + char, at + 1      # bash keeps this backslash
                else:
                    word, at = word + after, at + 2
            elif not cmd and (char == "$" and after == "(" or posix and char == "`"):
                mark, word = mark or "filled", word + char      # the sign stays in the word: there the shell writes
                inner, at = scan(text, shell, at + 1 + (char == "$"), ")" if char == "$" else "`", nested, bodies)
                nested.append(inner)
            else:
                if not cmd and char == "$" and value or cmd and char in "%!":
                    mark = mark or "filled"
                word, at = word + char, at + 1
        elif char == escape and after:
            if joined:
                at += 2 + (after == "\r")           # the shell joins the two lines
            else:
                start(at)
                word, at = word + after, at + 2
        elif char in "'\"" and not (cmd and char == "'"):
            start(at)
            quote, at = char, at + 1
        elif posix and char == "$" and after and after in "'\"":
            start(at)
            quote, at = ("$'" if after == "'" else '"'), at + 2
        elif shell == "PowerShell" and char == "@" and after and after in "'\"" and text[at + 2:at + 3] in ("\n", "\r"):
            close = text.find("\n" + after + "@", at + 2)       # a here-string: text, to the line that closes it
            start(at)
            word += text[at + 2:close if close >= 0 else size]
            mark = mark or ("filled" if after == '"' else "")
            at = close + 3 if close >= 0 else size
        elif char == "#" and word is None and not cmd:
            while at < size and text[at] != "\n":       # a comment: the shell does not read it
                at += 1
        elif closer and char == closer and (closer == "`" or depth == 0):
            end(at)
            return out, at + 1
        elif not cmd and after == "(" and (char == "$" or posix and char in "<>" or shell == "PowerShell" and char == "@"):
            start(at)
            mark = "loose"                          # what it prints becomes words of this command
            inner, at = scan(text, shell, at + 2, ")", nested, bodies)
            nested.append(inner)
        elif posix and char == "`":
            start(at)
            mark = "loose"
            inner, at = scan(text, shell, at + 1, "`", nested, bodies)
            nested.append(inner)
        elif char in " \t\r":
            end(at)
            at += 1
        elif char in ";|&()<>\n" or char in "{}" and (not posix or word is None and (not after or after in " \t\r\n;")):
            if word is not None and word.isdigit() and char in "<>" and text[began:at] == word:
                word, bare, mark = None, "", ""     # the 2 of 2>&1 is not a word
            end(at)
            op = next((known for known in ("&&", "||", "|&", ";;", "&>>", "&>", ">>", ">|", ">&", "<<<", "<<-", "<<",
                                           "<&", "<>") if text.startswith(known, at)), char)
            depth += (op == "(") - (op == ")")
            out.append((op, "op", op))
            at += len(op)
            while op == "\n" and waiting:           # a heredoc's body is text, to the line that ends it
                stop = re.compile(r"^[ \t]*" + re.escape(waiting.pop(0)) + r"[ \t]*\r?$", re.M).search(text, at)
                bodies.append(text[at:stop.start() if stop else size])
                at = stop.end() if stop else size
        else:
            if not cmd and char == "$" and value or cmd and char in "%!":
                mark = "loose"
            start(at)
            word, bare, at = word + char, bare + char, at + 1
    end(size)
    return out, size


def simple(tokens: list, seen: dict, shell: str) -> list[list]:
    """A reading cut into simple commands: their words only. A redirect and its target are dropped, except
    a here-string's text, which is text the command is handed."""
    out, words, skip, closed = [], [], False, False
    for text, mark, raw in tokens + [("\n", "op", "")]:
        if mark != "op":
            if closed and not words and shell == "PowerShell":
                seen["computed"] = True         # ( ... ) and then words: what the brackets gave is run, or looked into
            closed = False
            if not skip:
                words.append((text, mark, raw))
            skip = False
        elif "(" not in text and ("<" in text or ">" in text):
            skip, closed = text != "<<<", False
        else:
            if words:
                out.append(words)
            words, skip, closed = [], False, text == ")"
    return out


def walk(words: list, shell: str, seen: dict, assigned: bool = False, inside: bool = False) -> None:
    """Sort one simple command into `seen`: a call of hc; a naming of hc that is only text; a program the
    guard cannot read into; a naming of hc it can make nothing of; a change of folder."""
    seen["step"] += 1
    at, step = 0, seen["step"]
    while at < len(words):
        text, mark, _ = words[at]
        if shell == "PowerShell" and text.startswith("$") and [word[0] for word in words[at + 1:at + 2]] in (["="], ["+="]):
            at += 2                             # $x = ...: the command is what follows
        elif not mark and (text in KEYWORDS or shell == "PowerShell" and text == ".") or ASSIGN.fullmatch(text):
            assigned, at = assigned or bool(ASSIGN.fullmatch(text)), at + 1
        else:
            break
    rest = words[at:]
    if not rest:
        return
    text, mark, raw = rest[0]
    name = base(text)
    folders = set(text.replace("\\", "/").lower().split("/")[:-1])
    named = sum(1 for word in rest if MENTION.search(word[0]) or word[1] and MENTION.search(word[2]))

    def only_text() -> None:        # hc is named in a program that reads or prints its words and runs none
        if named and inside:
            seen["strange"].append(text)        # but what a substitution prints becomes part of a command
        if named and name not in QUIET:         # and what it prints may be piped or written to something that runs it
            seen["data"], seen["first"] = seen["data"] + named, min(seen["first"], step)

    if mark:                                    # the shell fills in the program's own name
        twin = mark == "loose" and any(fnmatch.fnmatchcase(program + tail, name) for program in PROGRAMS for tail in ("", ".exe"))
        if named or twin or folders & HOMES:
            seen["strange"].append(raw)
        return
    if name in PROGRAMS or name.startswith("hc.exe.") or folders & HOMES:
        program = name if name in PROGRAMS else "hc" if name.startswith("hc") else "herdr-core"
        seen["calls"].append((program, rest[1:], assigned, rest))
        return
    if name == "rtk":
        at = 1
        while at < len(rest) and rest[at][0].startswith("-"):
            at += 1
        return walk(rest[at + (at < len(rest) and rest[at][0] in RTKRUN):], shell, seen, assigned, inside)
    if name in PREFIXES:
        if name == "command" and len(rest) > 1 and rest[1][0] in ("-v", "-V"):
            return only_text()                  # `command -v hc` only asks where it is
        at, option = 1, False
        while at < len(rest):
            if ASSIGN.fullmatch(rest[at][0]):
                assigned = True
            elif rest[at][0].startswith("-"):
                option, at = True, at + 1
                continue
            elif not re.fullmatch(r"\d+(?:\.\d+)?[smhd]?", rest[at][0]):
                break
            option, at = False, at + 1
        known = PROGRAMS | SHELLS | QUOTED | PREFIXES | SAFE | BLIND
        if option and at + 1 < len(rest) and base(rest[at][0]) not in known and base(rest[at + 1][0]) in PROGRAMS | SHELLS | QUOTED:
            at += 1                             # that word was the value of the option before it
        if name == "xargs":                     # it runs its command with words it reads from a pipe
            before = len(seen["calls"])
            if at >= len(rest) or "{}" in rest[at][0]:
                seen["blind"].append((name, step))
            walk(rest[at:], shell, seen, assigned, inside)
            if len(seen["calls"]) > before:
                seen["strange"].append("xargs " + rest[at][0])
            return
        return walk(rest[at:], shell, seen, assigned, inside)
    if name in SHELLS or name in QUOTED:
        args, inner = rest[1:], None
        flags = [word[0].lower() for word in args]
        spoken = "PowerShell" if name in ("powershell", "pwsh", "iex", "invoke-expression") else "cmd" if name == "cmd" \
            else "Bash" if name in SHELLS else shell
        if name in QUOTED:
            inner = " ".join(word[0] for word in args) if args else None
        elif name == "cmd":
            cut = next((index for index, flag in enumerate(flags) if re.fullmatch(r"/{1,2}[ckr]", flag)), None)
            inner = None if cut is None else " ".join(word[0] for word in args[cut + 1:])
        elif name in ("powershell", "pwsh"):
            cut = next((index for index, flag in enumerate(flags) if len(flag) > 1 and "-command".startswith(flag)), None)
            coded = next((index for index, flag in enumerate(flags)
                          if len(flag) > 1 and "-encodedcommand".startswith(flag) or flag == "-ec"), None)
            if cut is not None and (coded is None or cut < coded):
                inner = " ".join(word[0] for word in args[cut + 1:])
            elif coded is not None and coded + 1 < len(args):
                try:
                    blob = base64.b64decode(args[coded + 1][0])
                    inner = blob.decode("utf-16-le", errors="replace") + "\n" + blob.decode("utf-8", errors="replace")
                except ValueError:
                    inner = None
            elif not any(len(flag) > 1 and "-file".startswith(flag) for flag in flags):
                inner = " ".join(word[0] for word in args if not word[0].startswith("-")) or None
        else:
            cut = next((index for index, word in enumerate(args) if re.fullmatch(r"-[A-Za-z]*c", word[0])), None)
            inner = args[cut + 1][0] if cut is not None and cut + 1 < len(args) else None
        if inner is None or any(word[1] for word in args):
            seen["blind"].append((name, step))  # it runs text the guard cannot read, or cannot read whole
            if inner is None and named:
                seen["strange"].append(text)
        if inner is not None:
            read(inner, spoken, seen, assigned, inside)
        return
    if name in MOVERS:
        seen["moved"] = True
    if name in SAFE and not (name == "git" and any(GITRUNS.fullmatch(word[0]) for word in rest[1:])):
        return only_text()
    if name in BLIND:
        seen["blind"].append((name, step))
    if named:
        seen["strange"].append(text)


def read(command: str, shell: str, seen: dict, assigned: bool = False, inside: bool = False) -> None:
    """Every simple command in a command's text, sorted into `seen` (walk): the ones a substitution holds
    too. A heredoc's body is text."""
    nested, bodies = [], []
    tokens, _ = scan(command, shell, 0, "", nested, bodies)
    for words in simple(tokens, seen, shell):
        walk(words, shell, seen, assigned, inside)
    for inner in nested:
        for words in simple(inner, seen, shell):
            walk(words, shell, seen, assigned, True)
    if any(MENTION.search(body) for body in bodies):
        seen["data"], seen["first"] = seen["data"] + 1, 0


def record(target: str) -> dict | None:
    """What herdr-core holds for a terminal, or None if it has none. It raises when herdr-core does not answer."""
    done = subprocess.run(["hc", "get", target, "--json"], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=10, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return json.loads(done.stdout) if done.returncode == 0 else None


def templates() -> set[str]:
    """The names of herdr-core's templates (`hc templates --json`). It raises when herdr-core does not answer."""
    done = subprocess.run(["hc", "templates", "--json"], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=10, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    listed = json.loads(done.stdout).get("templates", [])
    return {str(item.get("name") if isinstance(item, dict) else item).lower() for item in listed}


def homes() -> set[str]:
    """The checkouts of this workspace's repository: its root and its git worktrees. It raises when git does not answer."""
    done = subprocess.run(["git", "-C", str(ROOT), "worktree", "list", "--porcelain"], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=20, check=True,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return {os.path.normcase(os.path.realpath(line[9:].strip())) for line in done.stdout.splitlines() if line.startswith("worktree ")}


LIVE = {"look": record, "roles": templates, "homes": homes}       # what the guard asks of herdr-core and of git


def wired(folder: Path) -> bool:
    """Whether a folder's settings run this very file before every Bash and every PowerShell call: named there, or
    named by a switchboard slot that is not off while the settings run the switchboard before both tools (2026-12-18:
    GithubMaster's own hooks are slots, the settings alone were read, and every helper start was refused)."""
    both = lambda group: all(re.fullmatch(group.get("matcher") or ".*", tool) for tool in ("Bash", "PowerShell"))  # noqa: E731
    try:
        groups = list(json.loads((folder / ".claude" / "settings.json").read_text(encoding="utf-8-sig"))["hooks"]["PreToolUse"])
        mine = HERE.read_bytes().replace(b"\r\n", b"\n")
        if any(both(g) and re.search(r"switchboard\.py\W+run\s+PreToolUse\b", str(h.get("command", "")))
               for g in groups for h in g.get("hooks", [])):
            try:
                slots = json.loads((folder / ".claude" / "switchboard.json").read_text(encoding="utf-8-sig"))["slots"]
                groups += [{"matcher": s.get("matcher"), "hooks": [{"type": "command", "command": s.get("command", "")}]}
                           for s in slots if s.get("event") == "PreToolUse" and s.get("mode", "on") != "off"]
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                pass
        for group in groups:
            if not both(group):
                continue
            for hook in group.get("hooks", []):
                command = str(hook.get("command", "")).replace("$CLAUDE_PROJECT_DIR", folder.as_posix())
                found = re.search(r"\"([^\"]*herdr_guard\.py)\"|'([^']*herdr_guard\.py)'|(\S*herdr_guard\.py)", command)
                path = next((part for part in found.groups() if part), "") if found else ""
                if hook.get("type") == "command" and path and Path(path).read_bytes().replace(b"\r\n", b"\n") == mine:
                    return True
    except (OSError, ValueError, KeyError, TypeError, AttributeError, re.error):
        pass
    return False


def verdict(program: str, args: list, assigned: bool, me: str, cwd: str, moved: bool, made: set, live: dict) -> str:
    """'' when a call is on the list, else the reason it is refused. `args` are the call's words after the
    program, each (word, mark, as written); `me` is this session's own terminal ('' outside Herdr); `cwd` is
    where the session stands; `moved` says the command changes folder first; `made` gathers the names of the
    helpers this command starts; `live` is what herdr-core and git can be asked."""
    texts = [word[0] for word in args]
    whole = not any(word[1] for word in args)
    if assigned:
        return "nothing may be set in front of it"
    if program == "herdr-core":
        return "herdr-core itself is not for a session"
    if any(word[1] == "loose" for word in args):
        return FILLED
    if program == "herdr-app":
        return "" if whole and len(texts) == 1 and texts[0] in APP else "herdr-app may be looked at (ls, commands, status) and nothing more"
    if not texts:
        return "bare hc opens a terminal"
    helped = texts[-1] in ("--help", "-h") and (len(texts) == 2 and not texts[0].startswith("-") or len(texts) == 3
                                                and texts[0] in ("file", "machine", "server") and texts[1].isalpha())
    if whole and (len(texts) == 1 and texts[0] in LOOKS or helped):
        return ""
    if any(word == "--on" or word.startswith("--on=") for word in texts):
        return "another machine has none of this workspace's rules"
    verb, rest, given, plain, dashed = texts[0], list(args[1:]), {}, [], False
    if args[0][1] or verb not in OPTIONS:
        return f"`{verb}` is not on the list"
    while rest:
        word, mark, _ = rest.pop(0)
        if verb == "run" and plain:             # after the program's name, the words are the program's, a -- too
            plain += [(word, mark)] + [(left[0], left[1]) for left in rest]
            break
        if word == "--" and not mark:           # hc reads no option after it
            dashed = verb != "run"
            plain += [(left[0], left[1]) for left in rest]
            break
        if not word.startswith("-"):
            plain.append((word, mark))
            continue
        name, glued, value = word.partition("=")
        if mark or name not in OPTIONS[verb]:
            return FILLED if mark else f"`{name}` is not allowed with hc {verb}" + (DASH if verb == "send" else "")
        if name in VALUED and not glued:
            value, mark, _ = rest.pop(0) if rest else ("", "", "")
            if mark:
                return f"the value of {name} is filled in by the shell, so the guard cannot read it: write it out"
        given[name] = value
    if verb in ("ls", "templates", "schema"):
        return "" if not plain else f"hc {verb} takes no name"
    if verb == "server":
        return "" if plain == [("status", "")] else "of hc server only `status` is allowed"
    if not me:
        return OUTSIDE

    def mine(target: str) -> str:
        if not target:
            return f"hc {verb} needs the helper it acts on"
        if "/" in target or "\\" in target:
            return "another machine has none of this workspace's rules"
        try:
            held = live["look"](target)
        except (OSError, ValueError, subprocess.SubprocessError):
            return SILENT
        if held is None and target in made:
            return ""                           # this same command starts it, under a name no terminal has yet
        return "" if isinstance(held, dict) and held.get("parent") == me else f"`{target}` is not a helper this session started"

    if verb == "run":
        if not plain or plain[0][1] or plain[0][0].lower() not in ("claude", "claude.exe"):       # the bare name, no path
            return "hc run may start claude and nothing else"
        extra = plain[1:]
        while extra:
            word, mark = extra.pop(0)
            if word == "--" and not mark:
                extra, dashed = [], True                    # what follows is the task, whatever it starts with
            elif word in ("--model",) and not mark:
                value, mark = extra.pop(0) if extra else ("", "")
                if mark or not MODEL.fullmatch(value):
                    return "--model takes a model's name, written out"
            elif word.startswith("--model=") and not mark:
                if not MODEL.fullmatch(word[8:]):
                    return "--model takes a model's name, written out"
            elif word.startswith("-") or mark and not word[:1].isalnum():
                return (f"claude may be given --model here and nothing else, not `{word[:40]}`" + DASH if not mark else
                        "a task that starts with what the shell fills in goes after --, so that it cannot turn into an option")
        if moved:
            return "the folder is changed earlier in the same command: start the helper in a command of its own, with --cwd"
        try:                # hc runs a template by its name, and a template's command can be anything
            if "claude" in live["roles"]():
                return "herdr-core has a template named claude, which would run in claude's place"
        except Exception:
            return "herdr-core did not list its templates, so the guard cannot tell what `claude` would run"
        folder = os.path.normcase(os.path.realpath(Path(cwd) / re.sub(r"^/([A-Za-z])/", r"\1:/", given.get("--cwd") or cwd)))
        try:
            ours = folder in live["homes"]()
        except Exception:
            return "git did not list this workspace's checkouts, so the guard cannot tell where the helper would start"
        if not ours or not wired(Path(folder)):
            return ("a helper may only start at the root of this workspace or of one of its git worktrees, "
                    "where the settings run this guard")
        try:
            own = live["look"](me)
        except (OSError, ValueError, subprocess.SubprocessError):
            return SILENT
        if not isinstance(own, dict):
            return "herdr-core does not know this session's own terminal"
        if own.get("parent"):
            return "a helper cannot start helpers"
        made.update({given["--name"]} if given.get("--name") else ())
        return ""
    if any(mark for _, mark in plain[:1]):
        return "the helper's name is filled in by the shell, so the guard cannot read it: write it out"
    if verb == "send":
        if len(plain) != 2:
            return "hc send takes the helper and one text"
        if plain[1][1] and not plain[1][0][:1].isalnum() and not dashed:
            return "text that starts with what the shell fills in goes after --, so that it cannot turn into an option"
    elif len(plain) > 1:
        return f"hc {verb} takes one helper"
    if verb == "wait" and "--children" in given:
        return mine(plain[0][0]) if plain and plain[0][0] != me else ""
    return mine(plain[0][0]) if plain else f"hc {verb} needs the helper it acts on"


def hidden(command: str) -> str:
    """The hc call the shell would make of a Bash line that names it nowhere the guard's own reader looks, or ""."""
    if not DRESSED.search(command):
        return ""                               # and hookkit is not loaded for the ordinary line
    if not (HERE.parent / "hookkit.py").is_file():             # in GithubMaster itself the kit has its own folder
        sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
    try:
        import hookkit
        lines = hookkit.commands(command)
    except Exception:                           # noqa: BLE001   this guard stands on its own reader when the kit is broken
        return ""
    return next((" ".join(argv) for argv in lines if argv and base(argv[0]) in PROGRAMS), "")


def judge(command: str, tool: str, me: str, cwd: str, live: dict | None = None) -> tuple[str, str]:
    """(the part of a command that is refused, why), or ("", "") when the command may run."""
    seen = {"calls": [], "data": 0, "first": 10 ** 9, "step": 0, "blind": [], "strange": [], "moved": False, "computed": False}
    read(command, tool, seen)
    made: set = set()
    for program, args, assigned, words in seen["calls"]:
        why = ("HC_SESSION, HC_SOCKET or HC_TERMINAL_ID is set in the same command, so hc would not act where the guard looks"
               if TAINT.search(command) else verdict(program, args, assigned, me, cwd, seen["moved"], made, live or LIVE))
        if why:
            return " ".join(word[0] for word in words), why
    if seen["strange"]:
        return seen["strange"][0], "it names hc in a place where the guard cannot read what will run"
    late = [name for name, step in seen["blind"] if step > seen["first"]]       # run after hc was named as text
    if late or seen["data"] and seen["computed"]:
        return (late or ["( )"])[0], "the command names hc before it, and this runs text the guard cannot read into"
    dressed = hidden(command) if tool == "Bash" and not seen["calls"] else ""
    if dressed:
        return dressed, "hc is called in disguise (encoded, or through a variable): write the call out plainly"
    return "", ""


def ledger(text: str) -> None:
    """One line where rebuild.notice shows it to Max before his next message. No git folder: no line, no error."""
    dot = ROOT / ".git"
    try:
        folder = dot if dot.is_dir() else ROOT / dot.read_text(encoding="utf-8").partition("gitdir:")[2].strip()
        with open(folder / "notice-ledger.jsonl", "a", encoding="utf-8") as book:
            book.write(json.dumps({"at": time.strftime("%Y-%m-%d %H:%M"), "by": "herdr.verbs", "what": text}) + "\n")
    except OSError:
        pass


def reply(raw: bytes) -> int:
    """The hook: 0 lets the tool call through, 2 refuses it and says why on stderr."""
    try:
        event = json.loads(raw.decode("utf-8", errors="replace"))
    except ValueError:
        return 0
    given = event.get("tool_input") if isinstance(event, dict) else None
    command = given.get("command") if isinstance(given, dict) else None
    if not isinstance(command, str) or event.get("tool_name") not in ("Bash", "PowerShell"):
        return 0
    cwd = event.get("cwd") if isinstance(event.get("cwd"), str) and event.get("cwd") else os.getcwd()
    global ROOT     # in a git worktree the main checkout's hooks run: the ledger is the worktree's, where rebuild.notice reads it
    at = Path(os.path.abspath(cwd))
    ROOT = next((tree for tree in ((note.parent / note.read_text(encoding="utf-8", errors="replace").strip()).resolve().parent
                                   for note in (ROOT / ".git" / "worktrees").glob("*/gitdir")) if tree == at.resolve() or tree in at.resolve().parents), ROOT)
    try:
        shown, why = judge(command, event["tool_name"], os.environ.get("HC_TERMINAL_ID", ""), cwd)
    except Exception as error:      # a guard that falls over exits 1, which Claude Code reads as no opinion: the door open
        named = MENTION.search(command)
        shown, why = (named.group(0), f"the guard could not read this command ({type(error).__name__})") if named else ("", "")
    if not why:
        return 0
    shown = " ".join(shown.split())[:120]
    ledger(f"hc was refused: `{shown}`: {why}")
    print(f"REFUSED (herdr.verbs): `{shown}`: {why}. {MAY}", file=sys.stderr)
    return 2


def selftest() -> int:
    import contextlib
    import io
    import shutil
    import tempfile
    global ROOT, read
    problems = []
    held = {"t5": {"parent": None}, "t7": {"parent": "t5"}, "mine": {"parent": "t5"}, "review": {"parent": "t5"},
            "t1": {"parent": None}, "theirs": {"parent": "t9"}}

    def look(target: str):
        if target == "slow":
            raise subprocess.TimeoutExpired("hc", 10)
        return held.get(target)

    def fed(raw: bytes) -> tuple[int, str]:
        said = io.StringIO()
        with contextlib.redirect_stderr(said):
            code = reply(raw)
        return code, said.getvalue()

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        home, bare, fake = Path(tmp) / "home", Path(tmp) / "bare", Path(tmp) / "fake"
        for folder in (home / ".claude" / "hooks", home / ".git", bare, fake / ".claude"):
            folder.mkdir(parents=True)
        shutil.copyfile(HERE, home / ".claude" / "hooks" / "herdr_guard.py")
        (home / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"PreToolUse": [{"matcher": "Bash|PowerShell", "hooks": [
            {"type": "command", "command": 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/herdr_guard.py"'}]}]}}), encoding="utf-8")
        (fake / ".claude" / "settings.json").write_text('{"note": "herdr_guard.py is named here and wired nowhere"}', encoding="utf-8")
        deck = Path(tmp) / "deck"                      # a workspace whose hooks a switchboard runs
        (deck / ".claude" / "hooks").mkdir(parents=True)
        shutil.copyfile(HERE, deck / ".claude" / "hooks" / "herdr_guard.py")
        (deck / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"PreToolUse": [{"matcher": "Bash|Edit|PowerShell", "hooks": [
            {"type": "command", "command": 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/switchboard.py" run PreToolUse'}]}]}}), encoding="utf-8")

        def slot(mode: str, matcher: str = "Bash|PowerShell") -> bool:
            (deck / ".claude" / "switchboard.json").write_text(json.dumps({"slots": [{
                "id": "PreToolUse:herdr_guard", "event": "PreToolUse", "matcher": matcher, "mode": mode,
                "command": 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/herdr_guard.py"'}]}), encoding="utf-8")
            return wired(deck)

        problems += ["a guard run as a switchboard slot is called not wired"] * (not slot("on") or not slot("quiet"))
        problems += ["a guard whose slot is off is called wired"] * slot("off")
        problems += ["a guard whose slot covers Bash only is called wired"] * slot("on", "Bash")
        ours = {os.path.normcase(os.path.realpath(folder)) for folder in (home, fake)}
        live = {"look": look, "roles": lambda: {"reviewer"}, "homes": lambda: ours}
        for label, tool, command, me, passes in CASES:
            command = command.replace("{bare}", bare.as_posix()).replace("{fake}", fake.as_posix())
            began = time.perf_counter()
            why = judge(command, tool, me, str(home), live)[1]
            if passes and why:
                problems.append(f"{label}: refused ({why})")
            elif not passes and not why:
                problems.append(f"{label}: was let through")
            if time.perf_counter() - began > 2:
                problems.append(f"{label}: took {time.perf_counter() - began:.0f} s to read")
        usual = 'hc run --bg --name review claude "hi"'      # hc runs a template by its name: one named claude is not claude
        if not judge(usual, "Bash", "t5", str(home), dict(live, roles=lambda: {"claude"}))[1]:
            problems.append("run claude while a template is named claude: was let through")
        if not judge(usual, "Bash", "t5", str(home), dict(live, roles=lambda: 1 / 0))[1]:
            problems.append("run claude while herdr-core cannot list its templates: was let through")
        if not judge(usual, "Bash", "t5", str(home), dict(live, homes=lambda: 1 / 0))[1]:
            problems.append("run claude while git cannot list the checkouts: was let through")
        if judge(usual, "Bash", "t5", str(home), live)[1]:
            problems.append("run claude at the workspace's own root: refused")
        native = (home / ".claude" / "settings.json").read_text(encoding="utf-8")       # the guard as a switchboard slot
        board = lambda matcher: (home / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"PreToolUse": [{  # noqa: E731
            "matcher": matcher, "hooks": [{"type": "command", "command": "python switchboard.py run PreToolUse"}]}]}}), encoding="utf-8")
        slot = lambda mode: (home / ".claude" / "switchboard.json").write_text(json.dumps({"slots": [{  # noqa: E731
            "event": "PreToolUse", "matcher": "Bash|PowerShell", "mode": mode,
            "command": 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/herdr_guard.py"'}]}), encoding="utf-8")
        board("Bash|Edit|PowerShell"), slot("on")
        if not wired(home):
            problems.append("the guard run by a switchboard slot: called not wired")
        slot("off")
        if wired(home):
            problems.append("the guard in a slot that is off: called wired")
        board("Edit"), slot("on")
        if wired(home):
            problems.append("the guard in a slot of a switchboard the settings do not run before Bash: called wired")
        (home / ".claude" / "switchboard.json").unlink()
        (home / ".claude" / "settings.json").write_text(native, encoding="utf-8")
        kept, ROOT = ROOT, home
        try:
            for raw in (b"", b"not json {", b"{}", b"[1, 2]", b"\xff\xfe\x81", b'{"tool_name": "Bash"}',
                        b'{"tool_name": "Bash", "tool_input": {"command": 5}}',
                        b'{"tool_name": "Bash", "tool_input": {"command": "echo \\"unbalanced"}}',
                        b'{"tool_name": "Write", "tool_input": {"file_path": "x"}}'):
                code, said = fed(raw)
                if code or said:        # input no hook should meet is never a reason to refuse
                    problems.append(f"input {raw[:40]!r}: exit {code}, said {said[:60]!r}")
            event = json.dumps({"tool_name": "Bash", "cwd": str(home), "tool_input": {"command": "hc exec git status"}}).encode()
            code, said = fed(event)
            book = home / ".git" / "notice-ledger.jsonl"
            lines = book.read_text(encoding="utf-8").splitlines() if book.is_file() else []
            if code != 2 or not said.startswith("REFUSED (herdr.verbs):"):
                problems.append(f"a refused call: exit {code}, said {said[:60]!r}")
            if len(lines) != 1 or json.loads(lines[0]).get("by") != "herdr.verbs":
                problems.append(f"a refused call left {len(lines)} lines in the ledger, not one by herdr.verbs")
            tree, own = home / "wt", home / ".git" / "worktrees" / "wt"      # a session in a git worktree of the workspace
            own.mkdir(parents=True, exist_ok=True)
            tree.mkdir(exist_ok=True)
            (own / "gitdir").write_text(str(tree / ".git"), encoding="utf-8")
            (tree / ".git").write_text(f"gitdir: {own}", encoding="utf-8")
            fed(json.dumps({"tool_name": "Bash", "cwd": str(tree), "tool_input": {"command": "hc exec git status"}}).encode())
            ROOT = home
            if not (own / "notice-ledger.jsonl").is_file() or len(book.read_text(encoding="utf-8").splitlines()) != 1:
                problems.append("a refusal in a git worktree went to the main checkout's ledger, where rebuild.notice never reads it")
            real, read = read, lambda *_: 1 / 0         # the guard's own fault must not open the door
            try:
                other = json.dumps({"tool_name": "Bash", "tool_input": {"command": "git status"}}).encode()
                broken = (fed(event)[0], fed(other)[0])
            except Exception as error:
                broken = type(error).__name__
            finally:
                read = real
            if broken != (2, 0):
                problems.append(f"when the guard itself fails on (an hc command, another command): {broken}, wanted (2, 0)")
        finally:
            ROOT = kept
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("HERDR GUARD " + ("FAILED" if problems else "OK"))
    return 1 if problems else 0


def main() -> int:
    if "--selftest" in sys.argv:
        return selftest()
    return reply(sys.stdin.buffer.read())


if __name__ == "__main__":
    sys.exit(main())

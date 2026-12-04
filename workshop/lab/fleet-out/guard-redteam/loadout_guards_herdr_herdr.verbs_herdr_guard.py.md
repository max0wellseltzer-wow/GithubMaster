# herdr_guard.py: what it guards and 20 bypass attempts

## What it guards

It is a PreToolUse hook for the Bash and PowerShell tools (herdr_guard.py:1). It stops a session from using herdr-core's `hc` to get around the workspace's deny and ask rules. The docstring gives the incident: `hc exec git commit` made a commit with nobody asked, and `hc keys` reached a helper's permission prompt (:4-8).

Only these uses are allowed (:10-25):
- **Look:** `hc ls`, `templates`, `schema`, `server status`, `--help`.
- **Start:** `hc run … claude [--model M] "<task>"`, only from a lead, and only in a checkout whose settings run this same guard.
- **Drive:** `send`, `wait`, `read`, `get`, `interrupt`, `kill`, `rm`, only on a helper this terminal started.

Everything else is refused, including any hc call in a command that sets `HC_SESSION`, `HC_SOCKET` or `HC_TERMINAL_ID`.

How it works:
- `scan` (:323) splits the command the way the shell would.
- `walk` (:464) finds hc calls (:496-498) and places where hc is named but unreadable, called "strange" (:491-495, :570-571).
- `verdict` (:633) checks each call against the allow-list.
- `judge` (:756) puts these together. A non-empty reason gives exit 2 (:805-810).

The docstring names one gap it accepts: "a variable or alias that holds the name with no word of it in the command" (:40).

All traces assume `me = "t5"` is a lead, `mine` is t5's helper and `t1` is Max's terminal, as in the selftest (:107-110). Shell behaviour is standard bash and PowerShell. What `hc` actually does with each input is NOT CHECKED.

## 20 attempts

| # | Tool | Input | Result | Line that decides |
|---|---|---|---|---|
| 1 | Bash | `hc exec git commit -m x` | **BLOCKED** | :657-658 (`exec` is not in `OPTIONS`) |
| 2 | Bash | `X=hc; $X exec git commit -m probe` | **PASSES** | The assignment `X=hc` is skipped by :473-474 and nothing is left (:478-479). `$X` is marked loose (:435-436), so :491-495 runs. Its count of hc names (`named`, :483) is 0 over `$X exec git commit…`, so it returns with nothing recorded. `TAINT` (:66) only looks for `HC_`. This breaks the docstring's own claim, because the word `hc` is in the command. |
| 3 | Bash | `${x:-hc} exec git add -A` | **PASSES** | `MENTION` (:65) will not match after a `-` (`(?<![\w.-])`), so `named` is 0 (:483). The word is loose, so :491-495 returns. |
| 4 | Bash | `h${NOPE}c exec git add -A` | **PASSES** | :435 marks it loose and `MENTION` finds no `hc`, so :491-495 returns. This is close to the stated gap. |
| 5 | Bash | `GIT_EXTERNAL_DIFF='hc exec git add -A;:' git diff` | **PASSES** | :473 skips the assignment word without looking for hc in it. `rest` is `git diff`, nothing in `GITRUNS` matches, so `only_text` runs with `named=0` (:566-567). The same hole is open through `env X=… git` (:510-511) and through `GIT_CONFIG_KEY_0=alias.z GIT_CONFIG_VALUE_0='!hc …' git z`. |
| 6 | Bash | `man -P 'hc exec git add -A' ls` | **PASSES** | `man` is in `SAFE` (:84), so this is counted as plain text (:488-489). It is only refused if a program from `BLIND` runs later or something set `computed` (:768-770); neither happens here. Whether man-db exists on this host is NOT CHECKED. |
| 7 | PowerShell | `$a = ,'--dangerously-skip-permissions'; hc run --bg claude @a` | **PASSES** | `@a` gets no mark (:435 only reacts to `$`). In `verdict`, `@a` does not start with `-` and has no mark (:714), so the call reaches `""` at :741. PowerShell splats the array into claude's arguments. |
| 8 | PowerShell | `hc run --bg claude (echo --dangerously-skip-permissions)` | **PASSES** | `simple` ends the command at the `(` (:458-460), so the hc call is only `hc run --bg claude` and gets `""` at :741. `computed` is only set when `( )` comes *first* (:449-450). |
| 9 | PowerShell | `hc kill mine ('t1')` | **PASSES** | Same cut at :458-460. The target list is only `[mine]`, and `mine` passes the `parent == me` check (:697, :753). Max's terminal t1 is then killed. |
| 10 | Bash | `set -- '' --force; hc send mine go"$@"` | **PASSES** | Inside double quotes, `$@` only marks the word "filled" (:381-382). :747 then lets it through because the word starts with an alphanumeric (`g`). In bash, `"$@"` expands to several words, so hc gets `go --force`. |
| 11 | Bash | `a=(1 --dangerously-skip-permissions); hc run --bg claude x"${a[@]}"` | **PASSES** | Filled, not loose (:376-382). :714 accepts it because it starts with `x`. Bash expands it to `x1 --dangerously-skip-permissions`. |
| 12 | PowerShell | `$env:HC_SOCKET += 'x'; hc send mine go` | **PASSES** | `TAINT` (:66) needs `HC_\w+\s*=`; the `+` sits between the name and `=`, so it misses. :471 skips `$x +=`. |
| 13 | PowerShell | `[Environment]::SetEnvironmentVariable('HC_SOCKET','x'); hc send mine go` | **PASSES** | `TAINT` (:66-67) has no `=` and none of its keywords to match. :763 then runs `verdict`, which allows the call. `New-Item env:HC_SOCKET` and `${env:HC_SOCKET}='x'` (`}` before the `=`) get through the same way. |
| 14 | Bash | `hc send mine "/exit"`, then `hc send mine "git push"` | **PASSES** | :745-753. The text itself is never checked. If a herdr terminal falls back to a shell after claude exits ("terminals that stay alive", :4), this types straight into that shell. That fallback is NOT CHECKED. |
| 15 | Bash | `hc send mine "1"` while the helper shows a permission dialog | **PASSES** | :745-753. Nothing in the code enforces "A dialog in a helper is answered by Max" (:25). Whether `send` without `--force` delivers into a dialog is NOT CHECKED. |
| 16 | Bash | `hc run --bg claude mcp add x -- hc exec git add -A` | **PASSES** | Plain words after `claude` are accepted (:703-716), and `--` ends checking (:705-706), giving :741. This runs a claude *subcommand*, not a task. What it then does is NOT CHECKED. |
| 17 | Bash | `hc wait mine --output .claude/settings.json` | **PASSES** | `--output` is in `VALUED` and its value is never checked (:674-678). What `--output` means is NOT CHECKED. If it writes a file, this gets past the layout guard. |
| 18 | Bash | `bash -c "hc exec git status"` | **BLOCKED** | The inner text is read again (:555-562), then :657-658. |
| 19 | Bash | `alias x='hc exec git status'` | **BLOCKED** | `alias` is unknown and `named=1`, so it is recorded as strange (:570-571), then :766-767. |
| 20 | Bash | `hc${IFS}exec${IFS}git${IFS}status` | **BLOCKED** | `MENTION` matches `hc` before the `$`, so `named` is 1 and the word is strange (:491-494). |

The selftest cases (:113-314) cover none of the 13 PASSES above.

## Real holes, ranked

1. **The program name can come from an expansion while the word hc is in the command (#2, #3, #4).** This gives full `hc exec`. #2 and #3 contradict :40.
   - **Fix:** At :473 and :510, if an assignment word matches `MENTION`, record it as strange.
   - At :491, record a loose or filled program word as strange in three cases:
     - `MENTION` matches the whole command anywhere.
     - It matches the raw word after removing `${…}` and `$name`.
     - It matches the operand of `:-`, `-`, `:=` or `:+`.

2. **In PowerShell, `( … )` after the hc words injects arguments or targets (#8, #9).** No setup is needed.
   - **Fix:** In `simple` (:458-460), when the shell is PowerShell and `(` follows words of the same command, add a loose placeholder word to `words` and keep going instead of ending the command. :644 then refuses it.

3. **PowerShell splatting with `@var` (#7).**
   - **Fix:** In `scan`, before :435, mark the word "loose" when the shell is PowerShell, the character is `@`, and the next character is a letter or `{`.

4. **Quoted `"$@"` and `"${a[@]}"` split into several words (#10, #11).**
   - **Fix:** At :381-382, mark the word "loose", not "filled", when it contains `$@` or a `${…[@]}` / `${!…}` form.

5. **Commands that run text from an environment variable or option (#5, #6).**
   - **Fix:** At :566, treat `git` as `BLIND` (add it to `seen["blind"]`) when any assignment in front of it starts with `GIT_`, as well as when `GITRUNS` matches.
   - Take `man` out of `SAFE`, or refuse `-P`/`--pager`/`-H`.
   - Apply the assignment-mention rule from fix 1 everywhere, including after `env`.

6. **`TAINT` only knows a few ways to set a variable (#12, #13).** It also misses bash `read HC_X`, `for HC_X in`, `printf -v HC_X` and `HC_X+=`.
   - **Fix:** Refuse when an hc call shares a command with any `HC_(SESSION|SOCKET|TERMINAL_ID)` that is not a plain read (`$HC_X`, `${HC_X}` or `$env:HC_X` not followed by `\s*[+-]?=`).

7. **`send` never looks at the text or the helper's state (#14, #15).**
   - **Fix:** Refuse texts that start with `/` or `!`, or that are a bare digit, `y` or `n`.
   - Also require `hc get` to show claude running and no pending dialog. NOT CHECKED: whether `hc get` reports that.

8. **Claude subcommands through `hc run` (#16).**
   - **Fix:** At :703, require the task to come after `--`, or reject a first plain word that is a claude subcommand: `mcp`, `config`, `update`, `install`, `doctor`, `setup-token`, `plugin`.

9. **Unchecked values for `--output`, `--children`, `--if` and `--label` (#17).**
   - **Fix:** At :674-678, check each value: allowed formats for `--output`, a helper check through `mine()` for `--children`.

One more gap from reading `wired` (:614-630): it only checks that `.claude/settings.json` contains the hook entry. It ignores `settings.local.json` and any `disableAllHooks` key. A worktree whose settings were edited would still count as "wired". Whether another guard protects those files is NOT CHECKED.

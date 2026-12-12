I checked every cited line against `loadout/guards/herdr/herdr.verbs/herdr_guard.py`. Almost all of the report's claims are true. I found one false claim, plus one assumption that the report never states.

## False or unsupported claims

1. **"The selftest cases (:113-314) cover none of the 13 PASSES above."** (report line 49). The count is wrong. The table marks attempts #2 to #17 as PASSES, which is **16**. Only #1, #18, #19 and #20 are BLOCKED. The other half of the sentence is true: none of the 16 PASSES inputs is in `CASES`, which runs from herdr_guard.py:113 to herdr_guard.py:314.

2. **The `hc run` PASSES (#7, #8, #16) rest on an unstated assumption.** These include "reaches `""` at :741". Before line 741, `verdict` also has to get through three live checks: no template named claude (herdr_guard.py:719-723), the folder is a checkout and is "wired" (herdr_guard.py:724-731), and t5 has no parent (herdr_guard.py:732-739). The report's assumptions (report line 22) cover t5 being a lead. They never say that the current folder is a wired checkout or that herdr-core has no `claude` template. So these results hold only under that extra assumption, which the report does not state. Attempts #9, #10, #15 and #17 likewise rely on `hc get mine` returning `parent == me` (herdr_guard.py:697). The report's "mine is t5's helper" assumption does cover that.

## Claims checked and true

- **Docstring:** the PreToolUse hook line (:1), the incident (:4-8), the allow-list (:10-25) and the stated gap (:40) all match.
- **Function locations:** `scan` :323, `walk` :464, `verdict` :633 and `judge` :756 are right. Exit 2 is at :805-810, inside `reply`. That is correct, though it is `reply` that does it, not `judge`.
- **#2:** `X=hc` is skipped by ASSIGN (:473-474), and `$X` is marked loose (:435-436). `named` is 0 and twin is false, so :491-495 returns and nothing is recorded.
- **#3 and #4:** the MENTION lookbehind `(?<![\w.-])` (:65) does not match after a `-`. `h${NOPE}c` has no `hc` word. Twin does not match either one.
- **#5:** the assignment is skipped without being checked (:473). `diff` does not match `GITRUNS` (:87), so `only_text` runs with `named=0` (:566-567). The `env` path through :510-511 is also accurate.
- **#6:** `man` is in `SAFE` (:84), the mention is counted as data (:488-489), and :768-770 does not fire.
- **#7:** `@a` gets no mark. :408 only reacts to `@(` and :396 only to here-strings. :714 does not refuse it.
- **#8 and #9:** in PowerShell, `(` is an op (:421) and `simple` cuts the command there (:458-460). `computed` is only set at :449-450.
- **#10 and #11:** `$@` and `${` inside double quotes only mark the word "filled" (:381-382). The alphanumeric first-character checks at :747 and :714 then let it through.
- **#12 and #13:** I tested the TAINT regex (:66-67) by hand against `+=`, `SetEnvironmentVariable(...)` and `${env:HC_SOCKET}=`. It misses all three. The `$x +=` skip is at :471.
- **#14 to #17:** `send` never checks its text (:744-753). After `claude`, `--` ends checking (:705-706). The `--output` value is never checked (:674-678).
- **#18 to #20:** the traces are right: :555-562 then :657-658; :570-571 then :766-767; and MENTION matching before `$` then :491-494.
- **`wired`:** it reads only `.claude/settings.json` (:617).
- **Ranked holes:** each one cites the right lines (:473, :510, :491, :644, :458-460, :435, :381-382, :566, :703, :674-678).

The fix is small: change "13" to "16", and add to the assumptions that the current folder is a wired checkout and that herdr-core has no `claude` template.

VERDICT: 4 keep

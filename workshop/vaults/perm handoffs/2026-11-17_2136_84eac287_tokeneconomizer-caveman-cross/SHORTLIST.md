# Shortlist after batch W2a (lead session's merge of X1-X6; rows cited as <file> row <n>)

Six agents crossed the parts independently (X1: 35 pairs, X2: 49, X3: 46, X4: 32; X5 ceilings; X6 residue).
The same children came back from several of them. Those are listed here. Nothing below is built or decided.

## A. A floor for the tool prune
Toolprune never denies a tool the host app's own instructions name; the floor is stated by class (all
host-app tools, all tools of a connector the user enabled), not by a fixed list; a denied tool that is
called or named is given back at once; the "applied" record is read back from the settings file, never
written from intent. Sources: X1 rows 3, 4, 33; X3 rows 15, 22; X2 row 30.
Evidence: 101 names denied in C:/GithubMaster, among them start_session, show_pane, ccd_pr, SendMessage,
all claude-in-chrome tools; 78 of 101 are host-app tools and 3 were used hours before being denied (X1,
its own script); TE's record says "applied: -" where the file holds 101 names. In the lead session's own
tool list the denied names are absent, so the deny does remove them (saving: 3,328 bytes of names).
TE already has `toolprune_protect` (empty by default) that takes patterns.

## B. Listed but never used: hide until called
Skill, agent and command entries that were never invoked stop being listed to the model and stay callable
by the user, the way megacave already is. Sources: X2 row 31; X3 row 25; X5 (largest headroom).
Evidence: the listing is 7.0-7.6% of context bytes; caveman is 28.2% of the 15,884 listed bytes; of its 23
entries 4 were ever invoked in 1,479 transcripts; about 4.5 KB for caveman's unused entries plus TE's 670 B.
Open: Claude Code documents no per-skill switch for a plugin's skills (skillOverrides excludes plugin
skills); Max's rule says token cost alone never switches a plugin off.

## C. A part with nothing to do starts no process
TE's hook has no matcher: sh, then python and about 60 imports on every event; 934 runs in GithubMaster
added 0 bytes. Caveman with its mode off still starts node 3 times a session and once per subagent.
Children: toolprune and the ledger computed from transcripts once per session or on command instead of a
live hook (loses loopguard); an exit at the shell line before any interpreter starts.
Sources: X1 row 26; X2 row 24; X3 rows 9, 37, 38. Cost in milliseconds: UNMEASURED (a bare Python start
was 383 ms in hooklab L5). Whether these hooks delay the turn: UNKNOWN.

## D. The terse reply, done the native way and carried by examples
One custom output-style file (native, sent with every request, cached; no hooks, no listing) holding: a
short rule (KERNEL size law: about 1-2 KB, where caveman's rule is 4,548 B and the shorter ultracave rule
measured better), caveman's floor (C4) and break rules (C3), 3-5 whole example replies instead of rule
prose (R4), a boundary "compress the reply, never the reasoning" (R1, R3), and length set by the kind of
question, not one ratio (R3). It replaces the Concise style rather than stacking on it.
Sources: X4 rows 1, 11, 13, 18; X3 rows 5, 14, 31.
Evidence: reply prose is 1.4% of context bytes and output 0.38-0.95% of tokens; "Answer concisely." alone
is -37% characters; caveman adds 3-6% over it, ultracave 35-41%; every stored mode cuts by a fixed ratio,
none is adaptive (X4, its own script on the 10-prompt file); no correctness check per mode exists;
instruction-only terseness cost accuracy in R4. Ceiling per X5: 0.09% of context at caveman strength,
0.57% at ultracave strength. A custom style does not reach non-fork subagents.

## E. One rent ledger for both tools
Replace "Savings: unknown" (caveman) and cost-only accounting (TE) by a per-piece class read from records:
RECEIPTED / STRUCTURAL / DORMANT / HARMFUL, with the bytes it put into context, the processes it started,
and what it changed (names really absent from the tool list; nudges against judge spend; mode ever on).
Sources: X3 rows 23, 24; X2 rows 2, 6; X6 (its own table: 7 STRUCTURAL, 9 DORMANT, 3 HARMFUL, 0 RECEIPTED).
Evidence: GithubMaster has no piece that measures whether a piece is used; transcripts already hold
invocation counts and hook text per source; hooklab L5 and L8 are earlier, unwired meters.

## F. Loop guarding without a second model process
TE's judge is a separate `claude -p` haiku call: 9.4k-10.2k tokens when it works, 3 timeouts at 180 s, 2
nudges ever; recorded loops held about 4,121 tokens (token-optimizer's ledger). Children: the judge as an
in-session subagent returning three fields; or a plain rule with no model (turns labelled by the paths they
write, an alarm line after 3 in a row); a nudge that is a plain question to the user.
Sources: X1 rows 8, 10; X3 rows 27, 45. Claude Code documents no loop detection for interactive sessions.
Token-optimizer also has loop detection (4 events).

## G. Megacave
As a token saver it is behind ultracave (about -32% against -41% versus the terse control; weak) and needs
a reader of Classical Chinese; no correctness check. What it contributes to the children above is two
properties, not its register: hidden until called (B) and "never claim savings" (A, E).
Sources: X4 rows 9, 22, 31; X3 row 8; X2 row 35.

## Not on the shortlist, and why
Microskills and repomap children (off, 0 facts, no saving in their one test, overlap native auto memory);
cavecrew children (3 invocations); caveman-compress children (0 invocations; sends file text out);
a learned per-repo shorthand or glossary (R5: costs context every session, fights existing meaning).

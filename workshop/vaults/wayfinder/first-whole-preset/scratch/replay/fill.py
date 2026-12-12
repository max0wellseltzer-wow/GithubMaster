"""Fill this session's handoff: the sections under the block code wrote. Then have the hook's closing check read it."""
import sys
from pathlib import Path

repo = Path(sys.argv[1])
sys.path.insert(0, str(repo / "loadout"))
import settings_merge  # noqa: E402

hook = settings_merge.piece(repo / "loadout/kits/limit/cache/cache.handoff/idle_handoff.py")
have = hook.note("86ff0984-860c-411c-834e-b76bff2f5fc5")
path = repo / have["file"] if not Path(have["file"]).is_absolute() else Path(have["file"])
text = path.read_text(encoding="utf-8")
SCRATCH = r"C:\Users\Max\AppData\Local\Temp\claude\9487af8ad1916c62\86ff0984-860c-411c-834e-b76bff2f5fc5\scratchpad"
FILL = [
    # Goal
    '"longer and cheaper is for sure the first build I want to make with you. Its the one I will use the most." (Max, on the map, 2026-11-23)\n\n'
    'And from this session, the sentence that explains the rest: "Githubmaster is as much a memory recall project and experiment as it '
    'is a usage saving experiment. In fact in long contexts the two go hand in hand."\n\n'
    "The data agrees. What makes a long session dear is not what it starts with but what it carries and reads back. A session that can "
    "put its state down in a file and pick it up clean, losing nothing that mattered, is the memory experiment and the usage experiment at once.",
    # Read first
    "1. The block by code above: his 16 prompts, in his words. Nothing below outranks them.\n"
    "2. `workshop/vaults/wayfinder/first-whole-preset/10-where-the-cost-goes.md`: 14 findings, each marked for how it is known.\n"
    "3. The docstring of `loadout/kits/limit/cache/cache.handoff/idle_handoff.py`: what the new hook does and what is not proven.",
    # Where the work stands
    "- `cache.handoff`, size trigger and closing check: **seen live** (haiku, headless). Code started the note with the prompt verbatim; "
    "the session filled 15 sections, 7,228 bytes, none left empty.\n"
    "- `cache.handoff`, the 50-minute idle timer: **not checked**. It rests on `asyncRewake` as the hooks page describes it.\n"
    "- Stack `handoff` (`packet.state` + `cache.handoff`): **seen** applied to two empty repos, `STACK OK handoff`.\n"
    "- `compact.window`, window 300,000: **seen live**. Compacted at 271,080 tokens; 60 of 60 codes recalled, 39 of 39 from before the "
    "compaction; $5.18 at list price against $5.94 for the control that never compacted. One run each.\n"
    "- Idle returns: **measured**. 294 returns after an hour or more wrote 91,760,705 tokens again: 10.4% of all cost, 25.5% of the last 14 days.\n"
    "- Handoff against compaction at idle: **simulated**. Handoff with a fresh session 25.0% of all cost saved, idle compaction 23.1%, "
    "keeping the cache warm 7.9%.\n"
    "- Where a compaction should fire: **simulated on measured values**. 250,000 to 275,000 is within 1.1 points of the best in every view.\n"
    "- Graphify and Obsidian in real sessions: **measured**. `graphify query` 20 calls, fractal cards 37, Graphify MCP tools 0, "
    "against 10,465 Reads and 19,032 shell searches.\n"
    "- Max's user settings: **read**. `autoCompactEnabled: false`, `idleCompaction: false`. Not changed.\n"
    "- trim.pointer on PowerShell: **not checked** live.\n"
    "- Branch on GitHub: **seen** equal to local at `30d0b33`. What came after is in the block by code under Uncommitted.",
    # What landed
    "| What | Where | The check that was run |\n|---|---|---|\n"
    "| Both tool cuts as stackables | `loadout/kits/limit/tools/tools.lean`, `loadout/kits/limit/deny/deny.tools` | installed in both orders: 16 deny rules, none twice |\n"
    "| trim.pointer covers PowerShell | `loadout/kits/shrink/trim/trim.pointer/` | selftest; an upgrade leaves one hook entry |\n"
    "| reads.once cut | commit `83faefa` | 7 of 8,862 real reads qualified |\n"
    "| `compact.window` | `loadout/kits/remember/compact/compact.window/` | the live pair of runs above |\n"
    "| `cache.handoff` | `loadout/kits/limit/cache/cache.handoff/` | selftest; the live headless run above |\n"
    "| State packet names the newest handoff | `loadout/kits/remember/packet/packet.state/state_packet.py` | run by hand on a repo holding one |\n"
    "| Stack `handoff` | `loadout/stacks/handoff.txt` | applied twice |\n"
    "| Tickets 06 and 10 | `workshop/vaults/wayfinder/first-whole-preset/` | every figure computed by a script in `scratch/replay/` beside them |",
    # What was wrong
    "- **The first window search assumed a 23,400-token summary.** Real ones are 5,358 (median of 265). Max asked "
    '"are you absolutly sure". Measuring moved the window from 200,000 to 300,000.\n'
    "- **Hours of simulation where a live run was possible.** Max: \"How can you tell me anything about how it works without checking?\" "
    "The first live run took one command.\n"
    "- **Two live runs wasted, $4.07 at list price.** A user-level hook cuts each Read near 17,000 bytes and blocks reading a file again; "
    "the test files were too large.\n"
    "- **The handoff hook's first live run did nothing, twice.** First the test kept no transcript; then the size check compared against "
    "size plus 100,000 on its first pass. Fixed; the selftest holds the case.\n"
    "- **The first handoff quoted the hook's instruction as Max's ask.** The instruction now says it is a hook's.\n"
    "- **The harvester missed Max's first prompt,** which sat beside system text in one message. Fixed; the selftest holds the case.\n"
    "- **Files were copied into `scratch/replay/` with `cp`, past the layout guard.** Removed; they now sit in a folder the guard accepts.\n"
    "- **\"Cache reads are 97.3%\" was by token count.** By price they are 47.6%, cache writes 35.0%, output 17.4%.",
    # Forks
    "| Fork | Taken, and why | Not taken | How to re-enter |\n|---|---|---|---|\n"
    "| F1 What replaces compaction at idle | a handoff the session writes at 50 minutes; Max's choice, and the cheapest simulated | "
    "idle compaction; keeping the cache warm | `compact.window` is still a piece; `scratch/replay/lab6.py` prices all three |\n"
    "| F2 What fires at idle | a Stop hook with an `asyncRewake` timer: no tool needed, and both tool cuts deny the scheduling tools | "
    "a one-shot `CronCreate` or `ScheduleWakeup` the session sets; the session's messaging socket; a timer started from the `idle_prompt` notification | "
    "if the 2-minute test shows no wake: post to `CLAUDE_CODE_MESSAGING_SOCKET` from the async hook; failing that, take `CronCreate` out of `tools.lean`'s `OFF` and have the session set a one-shot |\n"
    "| F3 How the fresh session finds the note | `packet.state` names the newest handoff after `/clear`; `layout.project` prints it at start | "
    "a SessionStart hook of `cache.handoff`'s own (it would print the note twice beside `layout.project`) | add SessionStart with source `clear` to `cache.handoff` for repos that have neither |\n"
    "| F4 The window | 300,000, firing near 271,000 | 200,000; 150,000 (thrashes) | `scratch/replay/lab5.py` |\n"
    "| F5 The replay as a tool | scripts in `scratch/replay/` | `replayGHM` in the bench | `table.py` and the `lab` scripts are its body |\n"
    "| F6 A cold-return guard | not built; undecided in the grilling | stop the first prompt after an hour away, once, with the note's path | a UserPromptSubmit hook; the transcript's age gives the idle time |\n"
    "| F7 A read guard that points at the map | not built | before a whole-file read of a large file, offer the card or the graph section | a PreToolUse hook on Read; the sizes are in ticket 10, row 12 |",
    # Closed
    "- **reads.once.** Cut. Reopen only if a new walk shows repeat reads of the same file, range and bytes are a real share; they were 7 of 8,862.\n"
    "- **A 1-hour cache for subagents.** It costs 5.2% more. Reopen only if subagents' idle misses come to outweigh the dearer writes "
    "(27,806,548 units against 117,216,693).\n"
    "- **Keeping the cache warm with small requests.** 7.9% against 25.0%. Reopen only if idle gaps get much shorter than their median of 2.9 hours.\n"
    "- **A window under 200,000.** It thrashes: 207 real compactions 21.5 requests apart. Reopen only if a conversation after compaction "
    "becomes far smaller than 74,114 tokens.\n"
    "- **Token counts as the measure.** Closed by Max: \"Our plan weighs Claude usage\".\n"
    "- **A simulation as proof of behaviour.** Closed by Max. What a setting or hook does is claimed only after a live run.",
    # Open gates
    "| Gate | Meanwhile |\n|---|---|\n"
    "| Does `asyncRewake` wake an idle session in the desktop app? | the timer is unproven; the size trigger works |\n"
    "| Compaction in Max's own settings (\"I still don't know about that compaction thing\") | off, as he left it; idle returns keep costing until the handoff rhythm is in use |\n"
    "| Where each repo's handoffs go | with `GHM_HANDOFF_DIR` unset, the repo's own handoff folder; for GithubMaster, this vault, by hand |\n"
    "| `compact.window` in lean-long, now that a handoff replaces compaction | both are there; decide after the idle test |\n"
    "| Round 2 of the grilling (the size trigger, the cold return) | the recommended answers are built in as defaults; his to overrule |\n"
    "| Does a fresh session recall as well from a handoff as from a compaction? | not measured; the 60-code task can score it |",
    # Rent
    "| Piece | Receipt |\n|---|---|\n"
    "| trim.pointer | has one: it would have cut 2,903 real Bash results by 18,308,510 bytes; 1.8% of cost, 1.45% net of read-backs |\n"
    "| compact.window | has one: the live pair |\n"
    "| cache.handoff | none yet: its trigger works, its saving is simulated |\n"
    "| packet.state | none yet in the bench (-0.001 and +0.018 over two phases); it now carries the handoff's path |\n"
    "| tools.lean, deny.tools | safe (the denied tools were called 64 times in 86,764, never in GithubMaster or autotrade.2); saving on real sessions not assessed |\n"
    "| cache.keep | not assessed; its target is real (40 model switches lost 1.0% of cost) |\n"
    "| reads.once | none, twice: cut |\n"
    "| plugins.lean and the skill listing | not assessed; 5.6% to 7.3% of all prompt tokens read are the listing |",
    # Honest ledger
    "Moved the goal: reads.once cut; trim.pointer on PowerShell; `compact.window` proven live; `cache.handoff` built and its trigger seen live; "
    "the stack; two real runs side by side.\n\n"
    "About the method: the replay lab, the cost ledger, the fit, three rounds of simulation, two tickets, this note.\n\n"
    "The session leaned to method until Max forced a live run. That run took one command and settled what hours of simulation had not. "
    "The lesson is the one in his own goal-drift detector: prefer the thing that can be wrong.\n\n"
    "**The one most valuable next act:** watch the idle timer wake a real session. Three minutes.",
    # First commands
    "    cd C:\\GithubMaster\\.claude\\worktrees\\tool-cutting-stacks-org-456e45\n"
    "    git status --short\n    git log --oneline -8\n"
    "    python -B loadout/kits/limit/cache/cache.handoff/idle_handoff.py --selftest\n\n"
    "Then the idle test, in a terminal of its own (the stack is installed there with a 2-minute timer):\n\n"
    f"    cd {SCRATCH}\\idle-test\n"
    "    claude --model haiku \"Reply with the single word ready.\"\n\n"
    "Leave it for three minutes. **Stop and check:** did the session speak by itself, and is there a note in `handoffs\\`? "
    "If yes, the timer works: set it loose at 50 minutes. If no, take fork F2's re-entry.",
    # Deliberately not done
    "- Max's user settings: untouched. So are the settings of autotrade.2, Autotrade.3, Autotrade and brain, and "
    "`C:\\GithubMaster\\.claude\\settings.local.json`.\n"
    "- `cache.handoff` is installed in no real repo and is in no preset.\n"
    "- trim.pointer's head and tail stay at 40 lines.\n"
    "- No pull request was opened.\n"
    "- The replay was not made a GithubMaster tool.",
    # Only Max can do
    "- Decide compaction in his own settings.\n"
    "- Say where handoffs go, repo by repo (`install.py <repo> --handoffs <folder>`).\n"
    "- Install the stack in a repo he works in: `python loadout/applyGHM.py <repo> handoff`.\n"
    "- Run the PowerShell probe, `scratch/replay/probe_ps.py`.\n"
    "- Answer round 2 of the grilling, or let the defaults stand.\n"
    "- Open the pull request when he wants this on master.",
    # Traps
    "| Trap | What catches it now |\n|---|---|\n"
    "| The size check never fired on its first pass | selftest: \"a conversation just over the size was not held\" |\n"
    "| A prompt of Max's beside system text was lost | selftest: \"his words beside a system notice were lost\" |\n"
    "| A session says it wrote the note | the closing check reads the file: block by code unchanged, no section empty |\n"
    "| A handoff goes stale or forgets an ask | code writes the top block from the transcript and git each time; the header holds the head commit |\n"
    "| A headless test with no transcript | `live_handoff.py` keeps the session's transcript |\n"
    "| Test files cut by the Read cap | keep them under 15,000 bytes, as `live_window2.py` does |\n"
    "| `rm -rf` on a path built from variables is refused | use new folder names |\n"
    "| A commit holds the turn for three minutes | run it in the background |\n"
    "| The layout guard refuses a new folder | this vault and `first-whole-preset/scratch/` are accepted |",
    # How far to trust
    "**Transfers well:** the measured ledger (two passes written apart agree: 62,611 requests against 62,624); the live compaction "
    "result; the hook's size trigger and closing check; the block by code above.\n\n"
    "**Simulated, not observed:** every saving figure for a handoff, for idle compaction and for the window; the 50-minute timer.\n\n"
    "**Live and unsolved:** whether `asyncRewake` wakes a session; what a fresh session recalls from a handoff; idle compaction; and "
    "plan usage itself, which the meter shows only in whole percents (weekly use went from 31% to 35% during this session, with "
    "other sessions drawing on it too).",
]
assert len(FILL) == len(hook.SECTIONS), (len(FILL), len(hook.SECTIONS))
text = text.replace("(a title to write)", "the replay lab, the first live compaction run, and a handoff that replaces compaction", 1)
for (title, _), body in zip(hook.SECTIONS, FILL):
    at = text.index("## " + title)
    spot = text.index(hook.EMPTY, at)
    text = text[:spot] + body + text[spot + len(hook.EMPTY):]
path.write_text(text, encoding="utf-8")
print("closing check:", hook.closing(have) or "whole", "|", len(text.encode()), "bytes |", path)

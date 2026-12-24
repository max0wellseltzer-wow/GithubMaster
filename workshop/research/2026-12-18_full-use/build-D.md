# Build D (2026-12-18)

#41 BUILT apps/mcp/ghm_mcp.py : python -B apps/mcp/ghm_mcp.py --selftest → GHM_MCP OK (12 checks; "tools/list: 2142 bytes for 7 tools")
    6 core tools (status, doctor, plan, usage, pulse, find_piece over PIECES.md) + ghm_tool door to 16 read-only commands
    (sync included). Writes are not behind the door (tested). Output cut at 6,000 chars, with the cut said.
    Installable piece: kits/find/route/route.door (registers it in a workspace .mcp.json; portable path inside GHM)
    : python -B loadout/kits/find/route/route.door/install.py --selftest → route.door OK
#28 EXTENDED loadout/plugins/pluginGHM.py + loadout/plugins/ghm-lean/mcp.json : python -B loadout/plugins/pluginGHM.py --selftest → PLUGINGHM OK
    New: a plugin's own mcp.json reaches its marketplace entry as mcpServers (never a root .mcp.json); a server file not
    in GHM is refused. Without ghm-lean/mcp.json the selftest printed "ghm-lean registers no ghm MCP server". README row added.
#27 EXTENDED install/cloud-setup.sh : temp HOME, installer forced to fail → "GithubMaster: ghm on PATH as a shim to …/GithubMaster", then `ghm version` → githubmaster 0.1.0
    `sh install/cloud-setup.sh --shim <clone>` writes only the shim (for cloudGHM.py to call).
    BUILT loadout/checks/doctor/doctor.cloud : python -B loadout/checks/doctor/doctor.cloud/install.py --selftest → doctor.cloud OK
    Run on GHM itself: "CLOUD PARITY: 51 items, 14 carried in a thread, 37 silent there (this session: cloud)".
    Separate piece, not a doctorGHM flag (doctorGHM.py is not mine; 854 lines).
#42 EXTENDED loadout/kits/watch/meter/meter.glance/glance.py : python -B …/meter.glance/install.py --selftest → meter.glance OK
    Adds tok N, leak P% (cache writes / all input), deck #ID title (DECK_HOME state.json), trips N (today's hook refusals).
    This session's real transcript: "tok 9,438,411 leak 2%". Trip wording is fixture-tested only (no real refusal seen).
#43 BUILT loadout/kits/shrink/briefs/briefs.style (ghm-lean.md, 1,236 bytes) : python -B …/briefs.style/install.py --selftest → briefs.style OK
    Sets outputStyle only when none is set. Changed from idea: lives in a piece, not apps/ (a root output-styles/ would load
    into every ghm-* plugin: pluginGHM AUTOLOADED). New family "style" was refused by makeGHM, so it sits in briefs/.
#48 EXTENDED .claude/agents/*.md (4 files: "Output cap: … 40 lines and 3000 characters") + loadout/kits/find/route/route.returncap/route_returncap.py
    : python -B …/route.returncap/route_returncap.py --selftest → route.returncap OK
    Changed from idea: no new SubagentStop piece; route.returncap already caps at 3,000 bytes. It now reads each agent's declared
    cap and says "<agent> broke its own declared cap of N". Not in any stack yet.
#49 BUILT loadout/checks/rerun/rerun.ci : python -B loadout/checks/rerun/rerun.ci/install.py --selftest → rerun.ci OK
    Offline: pytest + unittest failure lines from a CI log (gh timestamps stripped) → rerun once → REAL / FLAKY / MISSING.
#52 BUILT workshop/lab/subjects/worktree.py : python -B workshop/lab/subjects/worktree.py --selftest --time → worktree subject OK
    (1.18 s vs 4.46 s for the repo: subject's full clone). `ghm run lab` trial file, 3 lines → "3 of 3 held".
    Changed from idea: not a real git worktree (that shares remotes, so a probe could push). An empty repo reading the source
    objects through alternates, at the `git stash create` commit (uncommitted tracked edits). No remote, nothing to prune.
    Found: `git clone --shared` drops alternates for a shallow source (cloud clones are shallow), so the stash commit was missing.
#63 BUILT apps/mcp/ghm_sync.py : python -B apps/mcp/ghm_sync.py --selftest → GHM_SYNC OK; live → "SYNC: 2 clones; versions agree (ghm 0.1.0, deck 0.4.0)"
    Read-only. Has --json fingerprint and --compare other.json. Also reachable as ghm_tool name=sync.
    DESIGN-ONLY part: running it on the PC or phone and carrying the fingerprint over (blocker: those machines can't be reached from cloud).
#46 BUILT loadout/kits/limit/tools/tools.allowmine : python -B …/tools.allowmine/install.py --selftest → tools.allowmine OK
    Real transcripts here → "ALLOWMINE: 5 read-only rules asked 3+ times" (cat 9, head 9, ls 7, grep 4, wc 3). Writes nothing.

Checkup: python -B workshop/bench/checkupGHM.py → "42 checks, 14 faults". Mine are only `map` rows for the 5 new pieces;
the rest (win order, contract: ghm fit/prune, loom pieces) belong to other builders.

WIRING:
- python -B workshop/bench/benchGHM.py --map (new pieces: doctor.cloud, rerun.ci, route.door, briefs.style, tools.allowmine)
- python -B loadout/plugins/pluginGHM.py build ghm-lean (writes ghm-lean's mcpServers into .claude-plugin/marketplace.json), then `smoke ghm-lean`
- stacks: route.door + route.returncap to a lean/orbit stack; briefs.style to a talk preset (it sets outputStyle); doctor.cloud, rerun.ci, tools.allowmine are run by hand (no hook)
- loadout/cloudGHM.py: add a step `sh GithubMaster/install/cloud-setup.sh --shim GithubMaster` (the environment runs cloudGHM, not cloud-setup.sh)
- ghmGHM.py + CONTRACT.md: `ghm sync` → apps/mcp/ghm_sync.py; `ghm mcp` → apps/mcp/ghm_mcp.py (surface rows + cases)
- deck/CLAUDE.md (builder C or Max): "ghm" MCP tools as the cloud-thread alternative to Bash `ghm …`

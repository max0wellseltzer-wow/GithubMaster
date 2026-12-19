# githubmaster: eight tasks, and the well bug a live run found

Session 012R3Cnd (cloud), 2026-12-04. Max: "Do your 8 favorite tasks from here". Branch
`claude/intelligent-mayer-9e5xvz`; work done in the worktree `.claude/worktrees/forgejoin`.

## Where things stand

- PR 146 (max0wellseltzer-wow/GithubMaster#146) at bc5b1819: 13/13 CI green, merges clean, still a draft. Marking it
  ready was blocked by the auto-mode check: Max clicks "Ready for review". The organizer session (012R3CnapH9J…)
  refuses this session's messages (untrusted device); Max relays "146 final bc5b1819".
- The commits below sit on top of bc5b1819. Pushing them changes 146's head, so the organizer must hear the new sha.
- PR 172 (opsGHM, session 012R3CndjyWf…) merged an older head of this branch. When it merges master after 146,
  it takes bc5b1819's version of: the solo-Judge skip, the badAngles throw, the PER_AGENT cost line, the "the above"
  detector (master's v2 replaced all four).

## The eight

1. Fixtures pin the result: `"returns"` lists the fields a reader acts on; a missing one is an ERROR (`flowGHM.py`).
2. `python -B workshop/build/flowGHM.py storyboard <name>`: a workflow on one screen (phases, agents, gate, result).
3. `makeGHM.py --pattern tournament|map-reduce`: two more skeletons (7 in all), selftested clean.
4. One live githubmaster run, `stop: "distill"`: 1 agent, 45,229 tokens, 2 tool calls, 28 s. Run id wf_0a28a16d-0bf
   (resume it bigger with resumeFromRunId).
5. Its result recorded as a forge card: `workshop/build/forge/cards/2026-12-04_longer-cheaper-sure-first.md`;
   `forgeGHM.py life` shows it ("next: plan it").
6. The measured cost in `workshop/build/recipes/design-a-workflow.md` (distill row 0.05M, and the lesson).
7. This note.
8. Tidy-up: `near_flows` no longer matches on filler words; the stale `mm` worktree and branch removed.

## The bug the live run found

The forge well merged different quotes as echoes of one wish: `close()` needs only 3 shared words. The Distill agent
read the 4 cited lines and found 2 held other quotes. Fix: `echo(a, b)` in `forge/cycle.py` asks for
max(3, half the shorter quote's words), used only for the well's twins; `close()` stays for lessons and forged.
Selftest case added; the old rule fails it. The real well now has 20 wishes and 6 echo links (was 18 and 8).

## Open, Max's

- Should branch-sieve run live (up to 9 agents)? Its 8 taste notes are unread.
- Click "Ready for review" on 146.

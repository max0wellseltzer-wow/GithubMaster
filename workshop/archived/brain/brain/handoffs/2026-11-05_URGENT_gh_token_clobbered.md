# URGENT, read before launching any Console agent: AUTOTRADE_GH_TOKEN was clobbered with placeholder text
Status: OPEN — Max is fixing it by hand as of 2026-11-05 late. Do not run `setx AUTOTRADE_GH_TOKEN` yourself.

## What is wrong

**`AUTOTRADE_GH_TOKEN` in `HKCU\Environment` is not a token.** Measured this session:

| when | value | result |
|---|---|---|
| earlier tonight | `github_pat_[REDACTED 2026-11-13]...` (~93 chars) | the real token, seen in a registry read |
| then | `paste-the-new-token` (24 chars) | **401 Bad credentials** |
| after a fix attempt | `github_pat_...your real token...` (32 chars) | **401 Bad credentials** |

Something ran `setx AUTOTRADE_GH_TOKEN "paste-the-new-token"` — almost certainly a session following its own
instruction text literally. The second value is the same mistake repeated from a different instruction.

**A real fine-grained token is ~93 characters. If `AUTOTRADE_GH_TOKEN` is 24 or 32 characters, it is placeholder
text.** Check the length before trusting it.

## Why it matters: it is the ONLY thing blocking the agent wave

`tools/agent_preflight.py` (added this session) checks every prerequisite. Current result:

```
OK    tools/wave_ids.json          agent_id, environment_id, github_env_id, vault_id, workspace_id all present
OK    workspace id                 wrkspc_01Jo579Fgo5G9RS79452NjyD
OK    briefs/_constitution.txt     5822 bytes
OK    briefs/*.txt                 16 briefs including all six Wave 1 jobs
OK    ANTHROPIC_API_KEY            real; /v1/models returns 200
FAIL  AUTOTRADE_GH_TOKEN           PLACEHOLDER TEXT
FAIL  repo access                  skipped: no usable token
```

**The sandbox mount is NOT broken and needs no work.** `tools/launch_wave.py` already mounts the root repo at
`/workspace/Autotrade` and all 11 submodules under `/workspace/projects/`, and the mount-path overlap problem is
already solved in there. The GT134 agent of 2026-11-05 reported `/workspace` empty and
`git ls-remote ... Invalid username or token` **because the token cannot clone** — the mount fails, so the sandbox
comes up bare and the agent correctly refuses to write code from memory. That agent behaved well; the environment
was broken.

**Every launch until this is fixed spends budget discovering the same thing.** Session
`sesn_015DEzjDAW8rbUhV3L6jBw2F` was launched into the broken state and should be stopped.

## Run this before launching anything

```
cd /d C:\Autotrade
python -I tools\agent_preflight.py
```

Want the last line `READY - every prerequisite checks out` and section 3 `all writable`. It is read-only: it starts
no agent and spends nothing.

## Rules for whoever reads this

1. **Never run `setx AUTOTRADE_GH_TOKEN` or any `setx` of a secret.** A session cannot verify what it is writing and
   has now destroyed this value at least twice. If a token must change, print the command for Max and let him run
   it — or better, point him at `sysdm.cpl` -> Environment Variables, where a wrapped paste cannot execute half a
   line as a command (which is exactly what happened: cmd reported
   `'AUTOTRADE_GH_TOKEN' is not recognized as an internal or external command`).
2. **Never write a placeholder into a real environment variable.** `paste-the-new-token` and
   `github_pat_...your real token...` are both in the record as having been saved for real.
3. **Check `agent_preflight.py` before every wave**, not after a failure.
4. The token needs all **12** repos — `Autotrade` plus the 11 `Autotrade-*` submodules — with Contents, Pull
   requests and Issues at read-write. `harness`, which GT134 targets, lives in `Autotrade-tv-tests`, so a token
   missing one submodule means an agent works and then cannot push.

## Also open, unrelated but higher priority than any card

**tv-guard allows `bash -c "rm -rf C:/Autotrade"`.** Confirmed by calling the real `decide()`, not by reading code.
Six shell-wrapper forms return ALLOW while a read-only `grep` whose pattern mentions a delete returns BLOCK. The
two-part fix and its tests are specified in `brain/handoffs/2026-11-05_ceedfaaa.md` under "Part Two A", and the
tests must be written with the Write tool because a heredoc carrying them trips the false positive they fix.
**This matters before a wave of agents gets shell access.**

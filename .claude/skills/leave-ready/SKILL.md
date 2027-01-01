---
name: leave-ready
description: Gets every approval and check-in set up before Max leaves a session running unattended. Use when Max says he is leaving or stepping out, wants a long run without him, asks to get permissions out of the way, or types /leave-ready.
---

# leave-ready

Max, 2026-11-30: "a /skill for when a user has to get all the permissions out of the way so claude can go on a
longer session without them because they are leaving". That day the merge queue stalled on four blocks that only
Max could clear, and each one was found only when it was hit. This skill finds them before he goes.

## 1. Walk the plan, list what it touches (5 minutes, before Max leaves)

Write the remaining work as steps. For each step, mark what it does that a person may have to allow:

| The step does | Where it gets blocked | What clears it before Max leaves |
|---|---|---|
| a shell command outside the usual (`gh api -X POST/PUT/DELETE`, delete files, install a tool) | Auto mode's safety check denies it, or a prompt waits | an allow rule in the repo's `.claude/settings.json` `permissions.allow` (committed; read by sessions with one repository), e.g. `"Bash(gh api -X POST repos/OWNER/REPO/pulls/*/requested_reviewers)"`; or Max does it now by hand |
| editing `.claude/settings.json` hooks or permissions | denied as "undermining oversight" | Max makes the edit himself, or approves it in chat now |
| a recurring scheduled task | denied as unwanted | Max asks for it in his own words, now |
| a host that is not allowed (`get_environment` lists them) | the network proxy refuses | `update_environment` (an approval card) now; in a repo that denies that tool (GithubMaster does, since 2026-12-04) Max adds the host in the environment's settings now |
| an API key | 401/403 | `request_credential` (a form) now |
| a file or tool on Max's own computer | not reachable | `request_computer_folder` now; in a repo that denies that tool (GithubMaster does) leave that step for his return |
| another session (send_message to it, or it waits on a permission card) | refused, or the other session stalls | Max opens that session by its exact title and sets its mode to Auto |
| a push (GitHub Actions runs nothing since 2026-12-31: the proof is local) | `.githooks/pre-push` refuses a tip verifyGHM did not prove | run `python -B workshop/bench/verifyGHM.py` (minutes) before each push; plan that time (step 3) |

The permission mode is picked by Max from the dropdown next to the prompt box. **Auto** runs most tool calls
without asking. Cloud sessions run file edits without asking in every mode. Command-line flags and
`defaultMode` in a settings file do not change a cloud session's mode. Bypass is not offered in the cloud.

## 2. Ask once, all together

One message to Max under `👉 YOUR TURN`: each approval as a numbered step (the exact click, or the exact line
to allow), the ones only he can do first. Fire every approval card this session still has (update_environment, request_credential,
request_computer_folder; a tool the repo denies becomes a numbered step for Max instead) in this same turn, so he
answers them all before he goes. Say what you will do if a
block comes up anyway: carry on with every step that does not depend on it, and list it for his return.
Never stand in for a blocked step with a made-up result.

## 3. Keep going without him

- Waits: a background loop (`run_in_background`) that polls and exits when the thing is done, plus one
  `send_later` check-in after the expected wait. Never a foreground sleep. Never end a turn with work left
  that does not depend on a block.
- Each check-in: read the loop's output, act, set the next check-in.
- A block that comes up anyway: try a safer way once. If there is none, write it at the top of the
  return note and carry on with the rest.

## 4. The return note

When Max is back, his first reply from you starts with: what finished (checked, with ids), what is
waiting and on what, and each block with the one step that clears it.

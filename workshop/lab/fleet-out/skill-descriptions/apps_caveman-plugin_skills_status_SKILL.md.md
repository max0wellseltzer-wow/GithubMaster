## Description now

`apps/caveman-plugin/skills/status/SKILL.md:3-5`:

> Say whether GithubMaster's caveman style is on in this session, and which of its hooks run. Use for /caveman:status, "is caveman on", "caveman status".

What it gets wrong for a skill finder:
- **The name `status` is generic** (`SKILL.md:2`). Requests like "git status", "CI status" or "PR status" can match on that word. The description never says it is only about caveman.
- **It leaves out the second job.** When no `caveman status:` lines are present, the skill says the hooks are not running and gives `/plugin` install and restart steps (`SKILL.md:13-18`). So "caveman isn't working" or "are the caveman hooks loaded?" should find it. The description doesn't say that.
- **It doesn't mark the line with the sibling skills.** Turning caveman on or off belongs to `skills/caveman` and `skills/off` (`apps/caveman-plugin/skills/caveman/SKILL.md:5-6`, `apps/caveman-plugin/skills/off/SKILL.md:4-5`). Step-by-step guides and full explanations belong to `/caveman:steps` and `/caveman:explain` (`apps/caveman-plugin/README.md:34-35`). This skill only reads state and never changes it.

## New description

```yaml
description: >
  Read-only check of GithubMaster's caveman reply-style plugin (caveman@githubmaster): reports whether caveman
  is on or off in this session and which of its hooks (SessionStart, UserPromptSubmit, SubagentStart) are
  running, by relaying the prompt hook's "caveman status:" lines unchanged. If those lines are missing, it says
  the plugin's hooks are not loaded and gives the /plugin install-and-restart steps. Use for /caveman:status,
  "is caveman on", "caveman status", "are the caveman hooks running", "caveman isn't working". Not for turning
  caveman on or off (/caveman:caveman, /caveman:off), not for /caveman:steps or /caveman:explain, and not for
  git, CI, PR or any other "status".
```

Where the facts come from: the hook names are in `apps/caveman-plugin/hooks/hooks.json:4,15,26`. Relaying the `caveman status:` lines unchanged is `SKILL.md:10-11`. The fallback steps are `SKILL.md:13-18`. The plugin id is `SKILL.md:16`.

## 8 requests that should find it

1. `/caveman:status`
2. "Is caveman on right now?"
3. "caveman status"
4. "Which caveman hooks are running in this session?"
5. "Did the caveman plugin load after I installed it?"
6. "Caveman doesn't seem to be doing anything. Are its hooks running?"
7. "Did I turn caveman off already this session?"
8. "Check whether caveman@githubmaster is active."

## 8 near misses that should not find it

| Request | Why not / where it belongs |
|---|---|
| "git status" / "what's changed in the repo?" | Git, not caveman. The old bare word "status" is the risk. |
| "What's the status of my PR / CI run?" | GitHub or CI state, not the reply style. |
| "Turn caveman off" / "talk normally" | Changes state. That is `skills/off` (`off/SKILL.md:4-5`). |
| "Turn caveman back on" / "be brief" | Changes state. That is `skills/caveman` (`caveman/SKILL.md:5`). |
| "Give me the next answer as full steps" | That is `/caveman:steps` (`README.md:34`). |
| "Explain that in full, plain words" | That is `/caveman:explain` (`README.md:35`). |
| "Run the caveman selftest" / "validate the plugin" | Repo testing: `cave.py --selftest`, `claude plugin validate` (`README.md:52-58`). No skill does this. |
| "Did caveman save money in the benchmark?" | Measurement history (`README.md:11-16`), not live session state. |

## Why

- **"caveman" is in every trigger and in the exclusions.** The generic name stays tied to this plugin, so git, CI and PR "status" requests fall away.
- **"Read-only" plus naming `/caveman:off` and `/caveman:caveman`** separates checking the state from changing it. Those are the closest neighbors, and they share trigger words like "caveman on".
- **The not-loaded and install-steps sentence** adds the troubleshooting requests (#5, #6). The skill body already handles them (`SKILL.md:13-18`), but the old description didn't show it.
- **Naming the three hook events** helps "which hooks" requests match. It is also accurate to `hooks.json`.

**NOT CHECKED:** I did not open `apps/caveman-plugin/hooks/cave.py`. So I haven't confirmed that the prompt hook really writes `caveman status:` lines, or what they list. The new description relies on `SKILL.md:10` for that. I also did not check how the skill finder weighs the description against the name, or whether it limits description length.

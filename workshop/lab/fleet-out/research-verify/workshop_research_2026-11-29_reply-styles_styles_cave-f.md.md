**The note names no sources at all.** cave-f.md is a prompt for an output style (frontmatter at cave-f.md:1-5, then instructions), not a research note. Almost everything in it is an instruction ("You should…", "Never cut…"), and instructions are not factual claims. The only checkable facts are inside its two worked examples, so I checked those against the repo where I could.

| # | Claim (line) | Source named | Verdict |
|---|---|---|---|
| 1 | "Merged in PR 65 (commit df4217b2)." (cave-f.md:21) | None | **NOT CHECKED.** I can't run git or reach GitHub, and nothing I read mentions PR 65 or df4217b2. It is the "Good" answer to a sample question, so it may be invented on purpose. |
| 2 | The setting to turn the style off lives in `.claude/settings.json` under `enabledPlugins` (cave-f.md:24, the "Bad" answer; cave-f.md:26 repeats the path) | None | **SUPPORTED** by the repo, not by any cited source. .claude/settings.json:396 has `"enabledPlugins": {`. |
| 3 | That file has a line `"caveman@githubmaster": true` (cave-f.md:27) | None | **NOT SUPPORTED** for the current file. .claude/settings.json:403 has `"caveman@githubmaster": false`. The key exists, but its value is already `false`, so the steps at cave-f.md:26-29 would find nothing to change right now. |
| 4 | Changing `true` to `false` and starting a new session removes the style (cave-f.md:28-29) | None | **NOT CHECKED.** This is about how Claude Code behaves at runtime. I can't verify it by reading files. |
| 5 | The style is "Concise, plus caveman compression" (cave-f.md:3) | None | **NOT CHECKED** as a factual claim. It describes the style itself. The repo does reference a caveman plugin (.claude/settings.json:397 `"caveman@caveman": false` and .claude/settings.json:409 `"repo": "JuliusBrussee/caveman"`), but I didn't read that plugin. |

Two other things to know:
- The note's own example contradicts the current config, as row 3 shows. Either the example was written while the plugin was on, or the steps are made up.
- NOT CHECKED: other files in `workshop/research/2026-11-29_reply-styles/` that might hold sources for this style. I read only cave-f.md and .claude/settings.json.

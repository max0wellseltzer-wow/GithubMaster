# Cloud environment changelog

One line per version. Newest at bottom. Never edit or delete a line.

| Version | Date | What changed | Who asked | Why |
|---|---|---|---|---|
| v001 | 2026-11-28 | first record: copy of the environment as it was found, nothing changed | Max | the environment had no copy in the repo |
| v002 | 2026-11-28 | setup script: graphify.cloud path fixed (`kits/graphify/` moved to `kits/find/graphify/`), the hooksPath, chmod and exclude lines made unable to fail, ends `exit 0`. Network: 7 Hugging Face hosts found added (huggingface.co and its CDNs), not by this session | Max (setup-script failure banner) | the old path made the last line fail, so every session's setup failed and graphify's MCP server was not wired |
| v003 | 2026-12-03 | network.md, variables.md, setup-script.sh | Max | found changed and not recorded: setup script now one line running loadout/cloudGHM.py; new variable CONSOLE_API_KEY |
| v004 | 2026-12-05 | network.md, setup-script.sh | Max (2026-12-05: forge sessions must get the savers too) | setup script: every repo with .claude/settings.cloud.json gets its preset limits, not only brain |
| v005 | 2026-12-13 | network.md, variables.md, setup-script.sh | Max (2026-12-10) | GithubMaster cloud sessions switched to the frugal preset on 2026-12-10 (commit bc173b59, .claude/preset.txt, which cloudGHM.py step 4 applies); recorded late, 2026-12-13, when spark-long had already replaced frugal (2026-12-12) |

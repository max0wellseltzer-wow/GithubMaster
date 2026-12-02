# Cloud environment changelog

One line per version. Newest at bottom. Never edit or delete a line.

| Version | Date | What changed | Who asked | Why |
|---|---|---|---|---|
| v001 | 2026-11-28 | first record: copy of the environment as it was found, nothing changed | Max | the environment had no copy in the repo |
| v002 | 2026-11-28 | setup script: graphify.cloud path fixed (`kits/graphify/` moved to `kits/find/graphify/`), the hooksPath, chmod and exclude lines made unable to fail, ends `exit 0`. Network: 7 Hugging Face hosts found added (huggingface.co and its CDNs), not by this session | Max (setup-script failure banner) | the old path made the last line fail, so every session's setup failed and graphify's MCP server was not wired |
| v003 | 2026-11-30 | record only, nothing changed by this session: the setup script found as one line that runs `loadout/cloudGHM.py` (the setup moved into git in commit 23d9674d, 2026-11-28; v002 was still the 25-line script). Network and variable names unchanged from v002 | found by the session that checked the environment | the newest version folder must be the current environment, and it was not |

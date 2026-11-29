# Cloud environment changelog

One line per version. Newest at bottom. Never edit or delete a line.

| Version | Date | What changed | Who asked | Why |
|---|---|---|---|---|
| v001 | 2026-11-28 | first record: copy of the environment as it was found, nothing changed | Max | the environment had no copy in the repo |
| v002 | 2026-11-28 | setup script: graphify.cloud path fixed (`kits/graphify/` moved to `kits/find/graphify/`), the hooksPath, chmod and exclude lines made unable to fail, ends `exit 0`. Network: 7 Hugging Face hosts found added (huggingface.co and its CDNs), not by this session | Max (setup-script failure banner) | the old path made the last line fail, so every session's setup failed and graphify's MCP server was not wired |
| v003 | 2026-11-29 | setup script: the preset applied is `sure-quality` (lean-long plus three quality steps) instead of `lean-talk`; caveman stays installed but off by default | Max ("new preset replaces lean-long as default") | quality first: caveman dropped must-say facts more often (lean-talk 39/48 against lean-long 41/48) |

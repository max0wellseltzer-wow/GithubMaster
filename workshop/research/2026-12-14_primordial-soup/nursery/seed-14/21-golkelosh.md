<!-- rank 21; operator apoptosis (L0); generation 1; parents: deck:lace/census.py; roots: deck:lace/census.py; fitness 0.2939 = novelty 0.687 x heredity 0.431 x (0.6 + density 0.392) x (1 + outcross 0.0) -->
# census
on real runs (https://blog.jetbrains.com/ai/2026/07/rtk-claude-code-token-savings/). Under prompt caching the number
and what each one re-read, not bytes.
CLI only, no hook handlers: `deck lace census [TRANSCRIPT_OR_DIR ...] [--json] [--days N]`.
"recheck", "retry", "poll", "clerk"]
GIT_CMD = re.compile(r"^git\s+(?:add|commit|push|pull|fetch|merge|checkout|switch|rebase|stash|reset|restore|tag|"
r"cherry-pick|rm|mv|worktree|clone|remote|config|init|am|apply|revert|clean)\b|^gh\s")
RUN_CMD = re.compile(r"^(?:\S*python[\d.]*(?:\.exe)?|py|node|npm|npx|pnpm|yarn|pip[\d.]*|uv|cargo|go|make|cmake|"
r"docker|bash|sh|pwsh|powershell|deno|bun|java|dotnet|ruby|curl|wget|\./\S+|\S+\.(?:py|sh|ps1))\b")
SHELL_CMD = re.compile(r"^(?:mkdir|cp|mv|rm|touch|chmod|chown|ln|echo|printf|tar|unzip|zip|sleep|kill|pkill|export|"
r"source|cd|set|true|which|env|date|tee|sort|uniq|awk|sed\s+-i|jq|xargs|diff|patch)\b")
AGENT_TOOLS = ("Task", "Agent", "SendMessage", "TaskOutput")
EDITS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
READ_CMDS = re.compile(r"^(?:ls|cat|find|head|tail|grep|egrep|rg|tree|wc|pwd|less|more|file|stat|du|"
r"sed(?!\s+-i)|git\s+(?:status|log|diff|show|ls-files|grep|blame|branch))\b")
ORIENT_CMDS = re.compile(r"^(?:ls|cat|find|tree|pwd)\b")
CLERK_CMD = re.compile(r"(?:^|[\s;&|(])deck(?:\.exe)?\s+(?:log|note|handoff|step-done|name|step)\b")
TARGET_HINT = {"orient": "hand the session a map at start (no re-discovery)",
"clerk": "do the bookkeeping in hooks, not as model calls",
"retry": "answer a failure with its fix or a stored hint",
"recheck": "answer an unchanged check from memory (res_judicata)",

"""Keep the connectors a repo never calls out of its sessions: their tool lists stop riding along in every request.

    python <GithubMaster>/loadout/kits/limit/tools/tools.connectors/install.py <repo> --deny "<server name>" [...]
    python <GithubMaster>/loadout/kits/limit/tools/tools.connectors/install.py <repo> --all-claude-ai
    python <GithubMaster>/loadout/kits/limit/tools/tools.connectors/install.py <repo> --cloud-unused
    python <GithubMaster>/loadout/kits/limit/tools/tools.connectors/install.py <repo> --cloud-environment
    python <GithubMaster>/loadout/kits/limit/tools/tools.connectors/install.py <repo> --keep <tool> [...]
    python <GithubMaster>/loadout/kits/limit/tools/tools.connectors/install.py <repo> --unused
    python install.py --selftest

Writes one or both of two documented settings into <repo>/.claude/settings.json (code.claude.com/docs/en/settings-reference
and /mcp, read 2026-11-24):

    --deny NAME       adds {"serverName": NAME} to `deniedMcpServers`. A denied server is refused wherever it is
                      defined, a claude.ai connector included, by the name Claude Code shows for it ("claude.ai Slack").
    --all-claude-ai   sets `disableClaudeAiConnectors` to true: none of the connectors Claude Code fetches from the
                      user's claude.ai account loads in this repo. The docs say it does not reach connectors a cloud
                      host or the desktop app hands a session itself.
    --cloud-unused    adds the tools in CLOUD_UNUSED to `permissions.deny`: tools a claude.ai cloud host hands every
                      session itself (so the two settings above do not reach them), sent in full in every request,
                      and never needed for coding work in a repo. Counted in a cloud session 2026-11-28: of the
                      ~36 `claude-code-remote` tools, the 22 here run other sessions, scheduled tasks, webhooks,
                      session tags and the user's computers; the Claude Docs tools make docs nobody asked for.
                      Kept, because the host's own rules call them: read_documentation, add_repo,
                      register_repo_root, subscribe/unsubscribe_pr_activity, get_session, get_environment,
                      create/update_environment, request_credential, confirm_repository_trust, list_repos, send_later.
                      On a PC these names do not exist, so the rules cost nothing there.
    --cloud-environment  adds create_environment and update_environment to `permissions.deny`: the two largest
                      cloud host tools (15,319 and 14,366 bytes of the 233,255 bytes of tool definitions a cloud
                      session in GithubMaster started with, 2026-12-04). --cloud-unused keeps them because the host's
                      rules call them; with them denied a session cannot propose an environment or a network or
                      setup-script change, and the owner makes those in Settings. Max chose it for GithubMaster,
                      2026-12-04. NOT measured: the start after either cloud cut (a rule here is only proven by the
                      first request of the next cloud session).
    --keep TOOL       a cloud host tool this repo's own skills call stays: its full name goes to
                      config/tools-kept.txt (the list tools.lean and tools.core keep too), its rule is taken out, and
                      no later --cloud-unused or --cloud-environment puts it back. GithubMaster keeps send_message
                      and list_sessions (8,914 bytes together): its merge-queue skill tells the other sessions hands
                      off and lists who is live with them (Max, 2026-12-04).
    --unused          the repo's transcripts say which servers to cut: those whose tools its last WINDOW sessions
                      (tools.unused's window and readers, worktrees and subagents too) were offered and never once
                      called. Each is denied by the name Claude Code shows (`claude_ai_Gmail` in a tool's name is the
                      connector "claude.ai Gmail") and also gets the permission rule `mcp__<server>`, which reaches a
                      server the host hands a session itself, where `deniedMcpServers` may not. Never cut: a server
                      with one call in the window, and KEEP_SERVERS (claude-code-remote, github), whose tools the
                      cloud host's own rules call. No transcripts: nothing is cut.

Both are settings of the repo, so they follow it to every machine and leave the user's other repos alone. A name is
matched as the user labelled the server: this keeps tools out of the context, it is not a security control (the docs
say so, and name `serverUrl` and `serverCommand` for that). Refused before anything is written: no --deny and no
--all-claude-ai and no --cloud-unused or --unused; an empty name. `benchGHM.py --unused <repo>` lists the same
transcripts' unused connectors without writing anything.

nearest: tools.lean (denies built-in tools nobody calls) and plugins.lean (switches plugins off for a repo); delta: the
same cut for MCP servers and claude.ai connectors, which neither reaches.
Cost every session: none; it only removes. No hook.
Quality floor, written before testing (card 012 of ticket 19): "a connector with one call in the transcripts is
never proposed." Without --unused it proposes nothing: a name is denied only when it is typed. With it, a server
with one call in the window is never cut (the selftest checks it).
Measured (the selftest): the two settings written in the documented shape, merged with what the repo had, nothing
doubled. NOT measured: that a start is smaller with it (the card's kill test, `--startload`, is a paid run not made
here), and that Claude Code honours the keys as documented; no bench row. On Max's PC, ticket 16 counted 6
connectors loaded at start and 0 calls to them in 1,660 transcripts: that is the waste this is for.
Safe to run again. To undo: delete the names from `deniedMcpServers`, or the `disableClaudeAiConnectors` line.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

KEEP_SERVERS = {"claude-code-remote", "github"}   # the cloud host's own rules call these (docstring, --cloud-unused)

CLOUD_UNUSED = [f"mcp__claude-code-remote__{name}" for name in (
    "create_trigger", "update_trigger", "delete_trigger", "fire_trigger", "get_trigger", "list_triggers",
    "create_session", "send_message", "list_sessions", "list_events", "get_event", "archive_session",
    "unarchive_session", "interrupt_session", "set_session_tags", "set_session_title", "watch_url", "unwatch_url",
    "list_environments", "switch_environment", "list_computer_folders", "request_computer_folder")] + [
    f"mcp__Claude_Docs__{name}" for name in ("batch", "guide", "update", "create", "delete", "export", "query", "read")]
CLOUD_ENVIRONMENT = ["mcp__claude-code-remote__create_environment", "mcp__claude-code-remote__update_environment"]
# The cloud host's artifact server, whole (one server rule): seven tool definitions sent in full in every request,
# and server instructions that tell Claude to publish pages nobody asked for (more calls, more turns). A coding
# session in a repo does not need it; Max, 2026-12-19: "radically reduce the tokens GHM takes by default".
# A repo that wants artifacts keeps it with --keep mcp__claude-artifacts (config/tools-kept.txt).
CLOUD_ARTIFACTS = ["mcp__claude-artifacts"]
KEPT = "config/tools-kept.txt"                    # shared with tools.lean and tools.core: one list of what a repo keeps


def shown(server: str) -> str:
    """The name Claude Code shows for a server, from the one its tools carry: `claude_ai_Google_Drive` is the
    connector "claude.ai Google Drive" (an underscore in a connector's tool name may have been a space or not; a
    space is the guess, and the `mcp__` rule written beside it holds either way)."""
    return "claude.ai " + server[len("claude_ai_"):].replace("_", " ") if server.startswith("claude_ai_") else server


def unused_servers(repo: Path, projects: Path = Path.home() / ".claude" / "projects") -> dict:
    """The MCP servers whose tools the last WINDOW sessions of `repo` were offered and never called (tools.unused's
    window and readers). A server with one call is never in it, nor one in KEEP_SERVERS."""
    unused = settings_merge.piece(settings_merge.find_piece("tools.unused") / "install.py")
    window = unused.sessions(Path(repo).resolve(), Path(projects))
    paths = [path for session in window for path in session]
    servers = {name.split("__")[1] for name in unused.offered(paths) if name.startswith("mcp__") and name.count("__") >= 2}
    called = set(unused.calls_made(paths)["mcp_servers"]) if paths else set()
    cut = sorted(servers - called - KEEP_SERVERS)
    return {"sessions": len(window), "offered": sorted(servers), "called": sorted(called & servers), "cut": cut}


def install(repo: Path, deny: list | None = None, all_claude_ai: bool = False, cloud_unused: bool = False,
            unused: bool = False, projects: Path = Path.home() / ".claude" / "projects",
            cloud_environment: bool = False, keep: list | None = None) -> dict:
    repo, names = Path(repo).resolve(), [str(name).strip() for name in deny or []]
    if not repo.is_dir() or not (names or all_claude_ai or cloud_unused or unused or cloud_environment or keep) or "" in names:
        raise SystemExit("REFUSED: give a repo that is a folder, and --deny with a server's name, --all-claude-ai, --cloud-unused, --cloud-environment, --keep or --unused. Nothing was written.")
    wanted = [str(name).strip() for name in keep or []]
    if any(name not in CLOUD_UNUSED + CLOUD_ENVIRONMENT for name in wanted):
        raise SystemExit("REFUSED: --keep takes the full name of a tool --cloud-unused or --cloud-environment denies "
                         "(mcp__claude-code-remote__send_message). Nothing was written.")
    listed = repo / KEPT
    kept = set(listed.read_text(encoding="utf-8").split()) if listed.is_file() else set()
    if set(wanted) - kept:
        kept |= set(wanted)
        listed.parent.mkdir(parents=True, exist_ok=True)
        listed.write_text("".join(name + "\n" for name in sorted(kept)), encoding="utf-8", newline="\n")
    if cloud_unused:
        settings_merge.merge(repo, deny=[name for name in CLOUD_UNUSED if name not in kept])
    if cloud_environment:
        settings_merge.merge(repo, deny=[name for name in CLOUD_ENVIRONMENT if name not in kept])
    if wanted:
        settings_merge.merge(repo)                           # a repo with no settings file yet gets one to read below
    if unused:
        cut = unused_servers(repo, projects)["cut"]
        names += [shown(server) for server in cut]
        if cut:                                              # reaches a server the host hands the session itself too
            settings_merge.merge(repo, deny=[f"mcp__{server}" for server in cut])
    target = repo / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {"$schema": settings_merge.SCHEMA}
    held = settings.get("deniedMcpServers") or []
    settings_now = held + [{"serverName": name} for name in dict.fromkeys(names) if {"serverName": name} not in held]
    if settings_now:
        settings["deniedMcpServers"] = settings_now
    if all_claude_ai:
        settings["disableClaudeAiConnectors"] = True
    rules = settings.get("permissions", {}).get("deny", [])
    if wanted and set(wanted) & set(rules):                  # a tool kept now loses the rule an earlier run gave it
        settings["permissions"]["deny"] = [rule for rule in rules if rule not in wanted]
    settings_merge.save(target, settings)
    return settings


def selftest() -> int:
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    settings_merge.merge(repo, deny=["Read(**/.venv/**)"])
    target = repo / ".claude" / "settings.json"
    kept = json.loads(target.read_text(encoding="utf-8"))
    kept["deniedMcpServers"] = [{"serverUrl": "https://example.invalid/*"}]
    target.write_text(json.dumps(kept), encoding="utf-8")
    install(repo, ["claude.ai Slack", "filesystem", "claude.ai Slack"])
    install(repo, ["filesystem"], all_claude_ai=True)
    now = json.loads(target.read_text(encoding="utf-8"))
    bad += [f"deniedMcpServers is {now.get('deniedMcpServers')}"] * (now.get("deniedMcpServers") != [
        {"serverUrl": "https://example.invalid/*"}, {"serverName": "claude.ai Slack"}, {"serverName": "filesystem"}])
    bad += ["disableClaudeAiConnectors is not true"] * (now.get("disableClaudeAiConnectors") is not True)
    bad += ["the repo's own deny rule was lost"] * ("Read(**/.venv/**)" not in now.get("permissions", {}).get("deny", []))
    install(repo, cloud_unused=True)
    install(repo, cloud_unused=True)
    deny_now = json.loads(target.read_text(encoding="utf-8")).get("permissions", {}).get("deny", [])
    bad += ["--cloud-unused did not deny every CLOUD_UNUSED tool once"] * any(deny_now.count(n) != 1 for n in CLOUD_UNUSED)
    bad += ["--cloud-unused lost the repo's own deny rule"] * ("Read(**/.venv/**)" not in deny_now)
    kept_tools = ("read_documentation", "add_repo", "subscribe_pr_activity", "get_session", "request_credential")
    bad += ["--cloud-unused denied a tool the host's own rules call"] * any(n.endswith("__" + k) for n in CLOUD_UNUSED for k in kept_tools)
    bad += ["--cloud-unused denied an environment tool: that is --cloud-environment's choice"] * any(n in deny_now for n in CLOUD_ENVIRONMENT)
    install(repo, cloud_environment=True)
    install(repo, cloud_environment=True)
    deny_now = json.loads(target.read_text(encoding="utf-8")).get("permissions", {}).get("deny", [])
    bad += ["--cloud-environment did not deny both environment tools once"] * any(deny_now.count(n) != 1 for n in CLOUD_ENVIRONMENT)
    bad += ["--cloud-environment lost a --cloud-unused rule"] * any(n not in deny_now for n in CLOUD_UNUSED)
    two = ["mcp__claude-code-remote__send_message", "mcp__claude-code-remote__list_sessions"]
    (repo / "config").mkdir(exist_ok=True)
    (repo / KEPT).write_text("Workflow\n", encoding="utf-8")
    install(repo, keep=two)
    deny_now = json.loads(target.read_text(encoding="utf-8")).get("permissions", {}).get("deny", [])
    bad += ["--keep left a kept tool's rule in"] * any(n in deny_now for n in two)
    bad += ["--keep took out a rule nobody kept"] * (len(deny_now) != len(CLOUD_UNUSED + CLOUD_ENVIRONMENT) - 1)
    bad += ["--keep lost a name another piece kept"] * ((repo / KEPT).read_text(encoding="utf-8").split() != sorted(["Workflow"] + two))
    install(repo, cloud_unused=True, cloud_environment=True)
    deny_now = json.loads(target.read_text(encoding="utf-8")).get("permissions", {}).get("deny", [])
    bad += ["a later --cloud-unused denied a kept tool again"] * any(n in deny_now for n in two)
    for name in ("send_message", "mcp__claude-code-remote__get_session", "Workflow"):
        fresh = Path(tempfile.mkdtemp())
        try:
            install(fresh, keep=[name])
            bad.append(f"--keep {name} was accepted: it is no tool this piece denies")
        except SystemExit:
            bad += [f"a refused --keep {name} still wrote a file"] * any(fresh.iterdir())
    only = Path(tempfile.mkdtemp())
    one = install(only, ["github"])
    bad += ["--deny alone also switched every claude.ai connector off"] * ("disableClaudeAiConnectors" in one)
    for how in (dict(deny=[]), dict(deny=[" "]), dict()):
        fresh = Path(tempfile.mkdtemp())
        try:
            install(fresh, **how)
            bad.append(f"install with {how} was accepted")
        except SystemExit:
            bad += [f"a refused install with {how} still wrote a settings file"] * (fresh / ".claude").exists()
    try:
        install(repo / "no" / "such", ["x"])
        bad.append("a repo that is no folder was installed into")
    except SystemExit:
        pass
    lived, projects = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
    folder = projects / re.sub(r"[^A-Za-z0-9]", "-", str(lived.resolve()))
    folder.mkdir()
    offer = {"type": "attachment", "attachment": {"type": "deferred_tools_delta", "addedNames": [
        "mcp__claude_ai_Gmail__search", "mcp__linear__list", "mcp__github__get_me", "mcp__Claude_Docs__read", "Read"]}}
    call = {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "mcp__linear__list", "input": {}}]}}
    (folder / "s1.jsonl").write_text(json.dumps(offer) + "\n" + json.dumps(call) + "\n", encoding="utf-8")
    found = unused_servers(lived, projects)
    bad += [f"--unused cut {found['cut']}, not Claude_Docs and claude_ai_Gmail"] * (found["cut"] != ["Claude_Docs", "claude_ai_Gmail"])
    install(lived, unused=True, projects=projects)
    install(lived, unused=True, projects=projects)
    now = json.loads((lived / ".claude" / "settings.json").read_text(encoding="utf-8"))
    by_name = [e.get("serverName") for e in now.get("deniedMcpServers", [])]
    bad += [f"--unused denied {by_name} by name"] * (by_name != ["Claude_Docs", "claude.ai Gmail"])
    rules = now.get("permissions", {}).get("deny", [])
    bad += [f"--unused wrote the rules {rules}"] * (sorted(rules) != ["mcp__Claude_Docs", "mcp__claude_ai_Gmail"])
    empty = Path(tempfile.mkdtemp())
    install(empty, unused=True, projects=projects)
    bad += ["--unused with no transcripts denied something"] * bool(json.loads((empty / ".claude" / "settings.json").read_text(encoding="utf-8")).get("deniedMcpServers"))
    for item in bad:
        print("  " + item)
    print("TOOLS CONNECTORS FAILED" if bad else "TOOLS CONNECTORS OK (two documented settings written, merged, nothing doubled)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--deny", nargs="+", metavar="NAME", help="an MCP server or claude.ai connector, by the name Claude Code shows")
    ap.add_argument("--all-claude-ai", action="store_true", help="no claude.ai connector loads in this repo")
    ap.add_argument("--cloud-unused", action="store_true", help="deny the cloud host's tools a coding session never calls")
    ap.add_argument("--cloud-environment", action="store_true", help="deny the cloud host's create_environment and update_environment")
    ap.add_argument("--keep", nargs="+", metavar="TOOL", help="a cloud host tool this repo keeps, by its full name")
    ap.add_argument("--unused", action="store_true", help="deny the MCP servers this repo's last sessions were offered and never called")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    done = install(a.repo, a.deny, a.all_claude_ai, a.cloud_unused, a.unused, cloud_environment=a.cloud_environment, keep=a.keep)
    print("tools.connectors: denied " + (", ".join(e.get("serverName", "?") for e in done.get("deniedMcpServers", []) if "serverName" in e) or "none by name")
          + ("; every claude.ai connector off" if done.get("disableClaudeAiConnectors") else ""))

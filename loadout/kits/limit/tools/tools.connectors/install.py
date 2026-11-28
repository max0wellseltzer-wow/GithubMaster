"""Keep the connectors a repo never calls out of its sessions: their tool lists stop riding along in every request.

    python <GithubMaster>/loadout/kits/limit/tools/tools.connectors/install.py <repo> --deny "<server name>" [...]
    python <GithubMaster>/loadout/kits/limit/tools/tools.connectors/install.py <repo> --all-claude-ai
    python <GithubMaster>/loadout/kits/limit/tools/tools.connectors/install.py <repo> --cloud-unused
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

Both are settings of the repo, so they follow it to every machine and leave the user's other repos alone. A name is
matched as the user labelled the server: this keeps tools out of the context, it is not a security control (the docs
say so, and name `serverUrl` and `serverCommand` for that). Refused before anything is written: no --deny and no
--all-claude-ai; an empty name. Which connectors a repo never calls is not guessed here: `benchGHM.py --unused <repo>`
reads the transcripts and lists them.

nearest: tools.lean (denies built-in tools nobody calls) and plugins.lean (switches plugins off for a repo); delta: the
same cut for MCP servers and claude.ai connectors, which neither reaches.
Cost every session: none; it only removes. No hook.
Quality floor, written before testing (card 012 of ticket 19): "a connector with one call in the transcripts is
never proposed." It proposes nothing: a name is denied only when it is typed.
Measured (the selftest): the two settings written in the documented shape, merged with what the repo had, nothing
doubled. NOT measured: that a start is smaller with it (the card's kill test, `--startload`, is a paid run not made
here), and that Claude Code honours the keys as documented; no bench row. On Max's PC, ticket 16 counted 6
connectors loaded at start and 0 calls to them in 1,660 transcripts: that is the waste this is for.
Safe to run again. To undo: delete the names from `deniedMcpServers`, or the `disableClaudeAiConnectors` line.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

CLOUD_UNUSED = [f"mcp__claude-code-remote__{name}" for name in (
    "create_trigger", "update_trigger", "delete_trigger", "fire_trigger", "get_trigger", "list_triggers",
    "create_session", "send_message", "list_sessions", "list_events", "get_event", "archive_session",
    "unarchive_session", "interrupt_session", "set_session_tags", "set_session_title", "watch_url", "unwatch_url",
    "list_environments", "switch_environment", "list_computer_folders", "request_computer_folder")] + [
    f"mcp__Claude_Docs__{name}" for name in ("batch", "guide", "update", "create", "delete", "export", "query", "read")]


def install(repo: Path, deny: list | None = None, all_claude_ai: bool = False, cloud_unused: bool = False) -> dict:
    repo, names = Path(repo).resolve(), [str(name).strip() for name in deny or []]
    if not repo.is_dir() or not (names or all_claude_ai or cloud_unused) or "" in names:
        raise SystemExit("REFUSED: give a repo that is a folder, and --deny with a server's name, --all-claude-ai or --cloud-unused. Nothing was written.")
    if cloud_unused:
        settings_merge.merge(repo, deny=CLOUD_UNUSED)
    target = repo / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {"$schema": settings_merge.SCHEMA}
    held = settings.get("deniedMcpServers") or []
    settings_now = held + [{"serverName": name} for name in dict.fromkeys(names) if {"serverName": name} not in held]
    if settings_now:
        settings["deniedMcpServers"] = settings_now
    if all_claude_ai:
        settings["disableClaudeAiConnectors"] = True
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
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    done = install(a.repo, a.deny, a.all_claude_ai, a.cloud_unused)
    print("tools.connectors: denied " + (", ".join(e.get("serverName", "?") for e in done.get("deniedMcpServers", []) if "serverName" in e) or "none by name")
          + ("; every claude.ai connector off" if done.get("disableClaudeAiConnectors") else ""))

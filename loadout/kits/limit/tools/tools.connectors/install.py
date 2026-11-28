"""Keep the connectors a repo never calls out of its sessions: their tool lists stop riding along in every request.

    python <GithubMaster>/loadout/kits/limit/tools/tools.connectors/install.py <repo> --deny "<server name>" [...]
    python <GithubMaster>/loadout/kits/limit/tools/tools.connectors/install.py <repo> --all-claude-ai
    python install.py --selftest

Writes one or both of two documented settings into <repo>/.claude/settings.json (code.claude.com/docs/en/settings-reference
and /mcp, read 2026-11-24):

    --deny NAME       adds {"serverName": NAME} to `deniedMcpServers`. A denied server is refused wherever it is
                      defined, a claude.ai connector included, by the name Claude Code shows for it ("claude.ai Slack").
    --all-claude-ai   sets `disableClaudeAiConnectors` to true: none of the connectors Claude Code fetches from the
                      user's claude.ai account loads in this repo. The docs say it does not reach connectors a cloud
                      host or the desktop app hands a session itself.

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


def install(repo: Path, deny: list | None = None, all_claude_ai: bool = False) -> dict:
    repo, names = Path(repo).resolve(), [str(name).strip() for name in deny or []]
    if not repo.is_dir() or not (names or all_claude_ai) or "" in names:
        raise SystemExit("REFUSED: give a repo that is a folder, and --deny with a server's name or --all-claude-ai. Nothing was written.")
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
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    done = install(a.repo, a.deny, a.all_claude_ai)
    print("tools.connectors: denied " + (", ".join(e.get("serverName", "?") for e in done.get("deniedMcpServers", []) if "serverName" in e) or "none by name")
          + ("; every claude.ai connector off" if done.get("disableClaudeAiConnectors") else ""))

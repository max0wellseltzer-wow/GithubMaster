"""Plugins and mods: every one the repos hold, and whether this machine has it on.

    deck mods [--json] [--all]       one line each: name, kind, repo, state, and how to turn it on

Found in every repo Deck knows (deck/remember/repos.py): .claude-plugin/plugin.json (a plugin, or a mod when its
hooks/hooks.json loads function-hook "modules" or it ships types/), and .claude-plugin/marketplace.json (each
plugin it offers, including ones that live only there, like GithubMaster's ghm-lean, ghm-guard, ghm-find,
ghm-guide).

State: a plugin is "on" or "off" by enabledPlugins in ~/.claude/settings.json (a repo's own settings are named
when they decide), "installed" when ~/.claude/plugins/installed_plugins.json has it, else "not installed". A mod
is "installed" when ~/.claude/mods/NAME (CLAUDE_CONFIG_DIR when set) or ~/.claude/skills/NAME holds it, and "differs" when that copy's files
are not the repo's (the copy runs; the repo is the backup).
"""
import hashlib
import json
import os

from deck.remember import repos

# _runs: benchmark scratch (bench/save copies whole repos there: 96k files on the PC made deck mods run for minutes)
SKIP = {".git", "node_modules", "graphify-out", "__pycache__", ".venv", "venv", "archived", "archive", ".trash", "_runs"}
# data: a repo's raw data, results and records (repo-kit layout), never a plugin. Only the search skips it: a plugin's
# own data/ still counts when its copy is compared. C:\Autotrade\data alone (694k files) made deck mods take 81 s.
FIND_SKIP = SKIP | {"data"}


def _json(path: str):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _is_mod(plugin_dir: str, meta: dict) -> bool:
    hooks = _json(os.path.join(plugin_dir, "hooks", "hooks.json"))
    return "types" in meta or (isinstance(hooks, dict) and "modules" in hooks)


def found(roots: dict | None = None) -> list:
    """Every plugin, mod and marketplace entry under the repos."""
    out, offers = [], []
    for repo, top in (roots or repos.all_repos()).items():
        for folder, dirs, files in os.walk(top):
            dirs[:] = [d for d in dirs if d not in FIND_SKIP and (not d.startswith(".") or d in (".claude-plugin", ".claude"))]
            if os.path.basename(folder) != ".claude-plugin":
                continue
            home = os.path.dirname(folder)
            meta = _json(os.path.join(folder, "plugin.json"))
            if isinstance(meta, dict) and meta.get("name"):
                kind = "mod" if _is_mod(home, meta) else "plugin"
                out.append({"name": str(meta["name"]), "kind": kind, "repo": repo, "where": home,
                            "what": str(meta.get("description") or "")[:120], "market": ""})
            mkt = _json(os.path.join(folder, "marketplace.json"))
            if isinstance(mkt, dict) and isinstance(mkt.get("plugins"), list):
                for p in mkt["plugins"]:
                    if not (isinstance(p, dict) and p.get("name")):
                        continue
                    src = p.get("source")
                    where = os.path.normpath(os.path.join(home, src)) if isinstance(src, str) else home
                    offers.append({"name": str(p["name"]), "kind": "plugin", "repo": repo, "where": where,
                                "what": str(p.get("description") or "")[:120], "market": str(mkt.get("name") or "")})
    for o in offers:  # a marketplace entry whose source holds a plugin.json is that plugin, now with its market
        same = next((x for x in out if x["name"] == o["name"] and x["where"] == o["where"]), None)
        if same:
            same["market"] = same["market"] or o["market"]
        else:
            out.append(o)
    return out


def _tree_sig(folder: str) -> dict:
    sig = {}
    for f, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d not in SKIP]
        for n in files:
            if n.endswith((".bak", ".log")) or ".bak-" in n:
                continue
            p = os.path.join(f, n)
            try:
                with open(p, "rb") as fh:
                    sig[os.path.relpath(p, folder).replace(os.sep, "/")] = hashlib.sha1(fh.read()).hexdigest()
            except OSError:
                pass
    return sig


def state(row: dict, claude_home: str = "") -> str:
    ch = claude_home or os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    if row["kind"] == "mod":
        for place in (os.path.join(ch, "mods", row["name"]), os.path.join(ch, "skills", row["name"])):
            if os.path.isdir(place):
                a, b = _tree_sig(place), _tree_sig(row["where"])
                diff = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
                return "installed" if not diff else f"installed, differs from the repo copy in {len(diff)} file(s): " + \
                    ", ".join(diff[:3])
        return "not installed"
    key = f"{row['name']}@{row['market']}" if row["market"] else ""
    enabled = (_json(os.path.join(ch, "settings.json")) or {}).get("enabledPlugins") or {}
    if key and key in enabled:
        return "on" if enabled[key] else "off"
    inst = (_json(os.path.join(ch, "plugins", "installed_plugins.json")) or {}).get("plugins") or {}
    if key and key in inst:
        return "installed"
    if key:
        for repo, top in repos.all_repos().items():  # a repo's own settings turn it on for sessions there
            got = ((_json(os.path.join(top, ".claude", "settings.json")) or {}).get("enabledPlugins") or {}).get(key)
            if got is not None:
                return f"{'on' if got else 'off'} in {repo}"
    return "not installed"


def how(row: dict, st: str) -> str:
    if st.startswith(("on", "installed")) and "differs" not in st:
        return ""
    if row["kind"] == "mod":
        return f"copy {row['where']} to ~/.claude/mods/{row['name']}" if "differs" not in st else \
            "the running copy and the repo copy differ: decide which is right"
    if row["market"]:
        return f"/plugin install {row['name']}@{row['market']}"
    return f"claude --plugin-dir {row['where']}"


def origin(top: str) -> str:
    """OWNER/REPO of a checkout's GitHub origin, read from .git/config; '' when it has none."""
    try:
        with open(os.path.join(top, ".git", "config"), encoding="utf-8") as fh:
            text = fh.read()
    except OSError:
        return ""
    import re
    m = re.search(r'\[remote "origin"\][^\[]*?url\s*=\s*(\S+)', text)
    m = m and re.search(r"github\.com[:/]([^/\s]+/[^/\s]+?)(?:\.git)?/?$", m.group(1))
    return m.group(1) if m else ""


def cli(a: list) -> int:
    rows = found()
    for r in rows:
        r["state"] = state(r)
        r["how"] = how(r, r["state"])
    if "--json" in a:
        print(json.dumps(rows))
        return 0
    if not rows:
        print("no plugin or mod in the repos")
        return 0
    markets = {}
    for r in rows:
        if r["market"]:
            markets.setdefault(r["market"], r["repo"])
    for r in sorted(rows, key=lambda r: (r["kind"], r["repo"], r["name"])):
        print(f"{r['kind']:6} {r['name']:28} {r['repo']:18} {r['state']}" + (f"  -> {r['how']}" if r["how"] else ""))
    every = repos.all_repos()
    if markets:
        print("marketplaces (add once): " + "; ".join(f"/plugin marketplace add {origin(every[repo]) or every[repo]} ({m})"
                                                       for m, repo in sorted(markets.items())))
    return 0

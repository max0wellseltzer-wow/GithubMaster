"""Switch on, for one repo, the plugins its way of working needs, so its sessions load them wherever they run.

    python <GithubMaster>/loadout/kits/limit/plugins/plugins.on/install.py <repo> --on <plugin@marketplace> [--on ...]
    python install.py --selftest

A plugin switched on only in the owner's own settings is off wherever those are not read: in a cloud session's
bench run (`--setting-sources project,local`) lean-long's caveman did nothing in every row before 2026-11-24
(ticket 20). The repo's own .claude/settings.json can switch a plugin on for that repo; this writes that switch.
A switch the repo already has is kept, so a plugin plugins.lean or Max switched off stays off. A plugin that is
not installed on this machine is named in a warning: its switch is written, and a session loads nothing for it
until it is installed (`claude plugin install <plugin@marketplace>`). At least one plugin must be named.
Safe to run again.
"""

import argparse
import json
import sys
from pathlib import Path

G = next(p for p in Path(__file__).resolve().parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

INSTALLED = Path.home() / ".claude" / "plugins" / "installed_plugins.json"


def installed(record: Path = INSTALLED) -> set:
    try:
        return set(json.loads(record.read_text(encoding="utf-8-sig")).get("plugins", {}))
    except (OSError, ValueError):
        return set()


def install(repo: Path, on: list, record: Path = INSTALLED) -> list[str]:
    """Writes the switches; returns the plugins named that this machine has not installed."""
    if not on or not all(all(name.partition("@")[::2]) for name in on):   # both halves of name@marketplace must be there
        raise SystemExit("REFUSED: name each plugin to switch on as --on <plugin@marketplace>.")
    settings_merge.plugins(Path(repo).resolve(), {name: True for name in on})
    return sorted(set(on) - installed(record))


def selftest() -> int:
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    record = repo / "installed.json"
    record.write_text(json.dumps({"plugins": {"a@m": [{}]}}), encoding="utf-8")
    for wrong in ([], ["no-marketplace"], ["@m"], ["a@"]):
        try:
            install(repo, wrong, record)
            bad.append(f"{wrong or 'no plugin'} was accepted")
        except SystemExit:
            pass
    settings_merge.plugins(repo, {"b@m": False})            # switched off on purpose before: stays off
    missing = install(repo, ["a@m", "b@m", "c@m"], record)
    install(repo, ["a@m"], record)
    have = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["enabledPlugins"]
    bad += [f"switches are {have}"] * (have != {"b@m": False, "a@m": True, "c@m": True})
    bad += [f"not-installed warning named {missing}, not b@m and c@m"] * (missing != ["b@m", "c@m"])
    for item in bad:
        print("  " + item)
    print("PLUGINS ON FAILED" if bad else "PLUGINS ON OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("--on", action="append", default=[], help="a plugin to switch on, as name@marketplace")
    a = ap.parse_args()
    for name in install(a.repo, a.on):
        print(f"plugins.on: {name} is not installed here; run `claude plugin install {name}`", file=sys.stderr)
    print("plugins.on installed")

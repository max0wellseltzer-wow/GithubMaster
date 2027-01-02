"""Flows: reusable workflows. A flow is the list of steps a kind of task always goes through.

One TOML file each, in deck/flows/ (shared through this repo) or DECK_HOME/flows/ (this machine only):

    about = "Fix a bug: reproduce, fix, prove"
    paths = ["src/*", "tests/*"]          # optional: default --paths for tasks made from it
    steps = [
      "Reproduce it with a failing test",
      { text = "Run the tests", run = "deck-selftest" },   # run: a string that does the step
      "Write the handoff",
      { text = "Red team it", size = "large" },   # size: only for a large task (small: only for a small one)
    ]

Use: deck task add TITLE --flow NAME [--size small|large] (no --size: the title's risk picks it; normal keeps all). Then deck next shows the step; deck next --go runs its string and ticks it on success.
"""
import os
import tomllib

from deck.base import store



def flow_dirs() -> list:
    return store.kind_dirs("flows")


def all_flows() -> dict:
    out = {}
    for d in flow_dirs():
        for f in sorted(os.listdir(d)):
            if f.endswith(".toml"):
                try:
                    with open(os.path.join(d, f), "rb") as fh:
                        spec = tomllib.load(fh)
                    if not isinstance(spec.get("steps", []), list):
                        raise ValueError(f"steps = {spec['steps']!r:.40} is no list")
                except (OSError, ValueError) as e:  # ValueError: not TOML, or not UTF-8
                    spec = {"about": f"BROKEN: {e}", "steps": [], "broken": str(e)}
                spec["file"] = os.path.join(d, f)
                out[f[:-5]] = spec
    return out


def scaled(steps: list, size: str = "") -> list:
    """Recipe scaling: a step marked size = "large" is only for a large task, size = "small" only for a small one;
    no size keeps every step. The size key itself is dropped."""
    out = []
    for st in steps:
        want = st.get("size") if isinstance(st, dict) else None
        if want and size and want != size:
            continue
        out.append({k: v for k, v in st.items() if k != "size"} if isinstance(st, dict) else st)
    return out


def get(name: str) -> dict:
    flows = all_flows()
    if name not in flows:
        raise KeyError(f"no flow {name}. Have: {', '.join(flows) or 'none'}")
    if flows[name].get("broken"):
        raise ValueError(f"flow {name} is BROKEN: {flows[name]['broken']} ({flows[name]['file']})")
    return flows[name]

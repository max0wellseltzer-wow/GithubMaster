"""Recording hook traffic for deck replay (roadmap step 11). No Deck imports: the fast hook path can load it.

With config "record": true, every hook's input is appended to DECK_HOME/replay/<date>.jsonl, trimmed: tool outputs
are dropped (their size is kept) and long strings are cut. A Stop or an end keeps its context sizes and last words in
place of the transcript, so a replay needs no transcript file. The first event of a day also saves the state as it
was (<date>.state.json and <date>.config.json), so a replay starts where that day started.
"""
import json
import os
import shutil
import time

SKIP = {"statusline"}
CUT = 2000


def _home() -> str:
    return os.environ.get("DECK_HOME") or os.path.join(os.path.expanduser("~"), ".deck")


def on() -> bool:
    if os.environ.get("DECK_REPLAYING"):
        return False
    try:
        with open(os.path.join(_home(), "config.json"), encoding="utf-8-sig") as f:
            return json.load(f).get("record") is True
    except (OSError, ValueError, AttributeError):
        return False


def _trim(x, depth=0):
    if isinstance(x, str):
        return x if len(x) <= CUT else x[:CUT] + f"...[{len(x) - CUT} cut]"
    if isinstance(x, dict) and depth < 6:
        return {k: _trim(v, depth + 1) for k, v in x.items()}
    if isinstance(x, list) and depth < 6:
        return [_trim(v, depth + 1) for v in x[:200]]
    return x


def add(event: str, data: dict, extra: dict | None = None) -> None:
    if event in SKIP or not isinstance(data, dict):
        return
    d = {k: v for k, v in data.items() if k not in ("tool_response", "transcript_path") and not k.startswith("_")}
    if "tool_response" in data:
        d["_resp_chars"] = len(json.dumps(data["tool_response"], default=str))
        if isinstance(data["tool_response"], dict) and set(data["tool_response"]) & {"stdout", "stderr"}:
            d["tool_response"] = _trim({k: data["tool_response"].get(k) for k in ("stdout", "stderr")})
    d.update(extra or {})
    day = time.strftime("%Y%m%d")
    folder = os.path.join(_home(), "replay")
    try:
        os.makedirs(folder, exist_ok=True)
        snap = os.path.join(folder, f"{day}.state.json")
        if not os.path.exists(snap):
            for name, to in (("state.json", snap), ("config.json", os.path.join(folder, f"{day}.config.json"))):
                src = os.path.join(_home(), name)
                if os.path.exists(src):
                    shutil.copyfile(src, to)
            if not os.path.exists(snap):
                with open(snap, "w") as f:
                    f.write("{}")
        with open(os.path.join(folder, f"{day}.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps({"t": round(time.time(), 3), "event": event, "data": _trim(d)}, default=str) + "\n")
    except OSError:
        pass

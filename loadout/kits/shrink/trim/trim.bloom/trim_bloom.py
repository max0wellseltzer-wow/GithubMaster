"""trim.bloom: a Bloom filter over every tool output's chunks; a shell output already shown whole is not shown again.

    PostToolUse hook:  python -S -B .claude/hooks/trim_bloom.py --hook
    python trim_bloom.py --selftest

A chunk is a line of 30+ characters. Each chunk goes into a 4 KB filter (3 hashes) and into a chunk store kept in
the checkout's .git folder (bloom.json, never tracked). An output of 4+ chunks whose every chunk the filter says
"seen" is replaced by one pointer, but only when the store holds the exact bytes of each chunk (a false "seen"
never hides text) and the call is a shell command, whose stdout a hook may replace. The pointer prints the
false-positive rate.
"""

from __future__ import annotations

import hashlib
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

BITS, K, MIN_LINE, MIN_CHUNKS, CAP = 4096 * 8, 3, 30, 4, 3000
NAME = "bloom.json"


def key(chunk: str) -> str:
    return hashlib.sha1(chunk.encode("utf-8", "replace")).hexdigest()[:16]


def spots(chunk: str) -> list[int]:
    digest = hashlib.sha1(chunk.encode("utf-8", "replace")).digest()
    return [int.from_bytes(digest[i * 4:i * 4 + 4], "big") % BITS for i in range(K)]


def chunks_of(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines() if len(line.strip()) >= MIN_LINE]


def rate(n: int) -> float:
    return (1 - math.exp(-K * n / BITS)) ** K


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "PostToolUse":
        return None
    resp = ev.get("tool_response")
    text = resp.get("stdout") if isinstance(resp, dict) else resp
    if not isinstance(text, str):
        return None
    top = kit.root(ev)
    state = kit.load(top, NAME)
    bits = bytearray.fromhex(state.get("bits") or "00" * (BITS // 8))
    store, turn = state.get("store", {}), state.get("turn", 0) + 1
    found = chunks_of(text)
    hit = [c for c in found if all(bits[s // 8] >> (s % 8) & 1 for s in spots(c))]
    exact = [c for c in hit if store.get(key(c), [0, None])[1] == c[:400]]
    answer = None
    if isinstance(resp, dict) and len(found) >= MIN_CHUNKS and len(exact) == len(found):
        first = min(store[key(c)][0] for c in found)
        answer = kit.replace(resp, f"[bloom] all {len(found)} chunks of this output were shown earlier (first at turn "
                                   f"{first}), not repeated. Chunk store: {kit.home(top) / NAME}. "
                                   f"Filter false-positive rate now {rate(len(store)):.4%}.")
    for c in found:
        for s in spots(c):
            bits[s // 8] |= 1 << (s % 8)
        store.setdefault(key(c), [turn, c[:400]])
    if len(store) > CAP:
        store = dict(list(store.items())[-CAP:])
    kit.save(top, NAME, {"bits": bits.hex(), "store": store, "turn": turn})
    return answer


def selftest() -> int:
    top = kit.sandbox()
    big = "\n".join(f"line number {i} of a long build log with details" for i in range(6))
    ev = lambda out: {"hook_event_name": "PostToolUse", "cwd": str(top), "tool_name": "Bash", "tool_response": {"stdout": out}}
    bad = ["spoke on first sight"] * (reply(ev(big)) is not None)
    said = reply(ev(big))
    shown = said["hookSpecificOutput"]["updatedToolOutput"]["stdout"] if said else ""
    bad += ["no pointer on a repeat"] * ("first at turn 1" not in shown)
    bad += ["false-positive rate not printed"] * ("false-positive rate" not in shown)
    bad += ["spoke on a short output"] * (reply(ev("ok\nok")) is not None)
    bad += ["spoke on a partly new output"] * (reply(ev(big + "\na brand new line that was never shown before")) is not None)
    state = kit.load(top, NAME)
    state["store"] = {}                                   # a filter that says seen, with no bytes behind it
    kit.save(top, NAME, state)
    bad += ["hid text the store does not hold"] * (reply(ev(big)) is not None)
    return kit.report("trim.bloom", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)

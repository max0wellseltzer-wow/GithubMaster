"""Memory lines in boxes: box 1 is loaded at every start; what a session worked out again rises, what went unused sinks.

    python boxes.py load FILE BYTES                box 1 only, refused when it is over BYTES
    python boxes.py move FILE TRANSCRIPT [...]     rewrite FILE's boxes from what the transcripts (.jsonl) show
    python boxes.py --selftest

Line: `box | id | flags | keys | text`. keys are comma-separated words; a line is "used" in a transcript when every key
appears in the assistant's text. Rules per transcript: a line in box 2+ that was used (so it was worked out, not loaded)
rises to box 1; a box-1 line that was not used sinks one box (to at most 4). A line with the flag `ruling` (Max's) never
leaves box 1. Core only: use is a keyword match, not a judgement. Standard library only.
"""

import json
import sys
import tempfile
from pathlib import Path

LAST = 4


def spoken(path: Path) -> str:
    """Everything the assistant said in a transcript, lower case."""
    out = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            msg = json.loads(line).get("message") or {}
        except (ValueError, AttributeError):
            continue
        body = msg.get("content")
        if msg.get("role") == "assistant":
            out += [body] if isinstance(body, str) else [b.get("text", "") for b in body or [] if isinstance(b, dict)]
    return " ".join(out).lower()


def rows(text: str) -> list:
    return [[x.strip() for x in line.split("|", 4)] for line in text.splitlines() if line.strip() and not line.startswith("#")]


def move(text: str, said: list) -> tuple:
    """(new text, moves) for one list of transcript texts."""
    table, moves = rows(text), []
    for heard in said:
        for r in table:
            keys = [k.strip().lower() for k in r[3].split(",") if k.strip()]
            used, box = bool(keys) and all(k in heard for k in keys), int(r[0])
            if used and box > 1:
                moves.append(f"{r[1]}: box {box} -> 1 (worked out again)")
                r[0] = "1"
            elif not used and box == 1 and "ruling" not in r[2]:
                moves.append(f"{r[1]}: box 1 -> 2 (loaded, unused)")
                r[0] = "2"
    return "".join(" | ".join(r) + "\n" for r in table), moves


def load(text: str, budget: int) -> tuple:
    body = "".join(" | ".join(r[1:]) + "\n" for r in rows(text) if r[0] == "1")
    return (0, body) if len(body.encode()) <= budget else (1, f"REFUSED: box 1 is {len(body.encode())} bytes, over {budget}")


def selftest() -> int:
    text = "1 | m1 | ruling | alpha | never touch alpha\n1 | m2 | | beta | beta is slow\n3 | m3 | | gamma,delta | gamma needs delta\n2 | m4 | | eps | eps"
    new, moves = move(text, ["we saw gamma and delta again, then beta"])
    got = {r[1]: r[0] for r in rows(new)}
    bad = ["worked-out line did not rise"] * (got["m3"] != "1")
    bad += ["used box-1 line sank"] * (got["m2"] != "1")
    bad += ["ruling left box 1"] * (got["m1"] != "1")
    new, _ = move(text, ["nothing relevant"])
    got = {r[1]: r[0] for r in rows(new)}
    bad += ["unused box-1 line did not sink"] * (got["m2"] != "2")
    bad += ["ruling sank when unused"] * (got["m1"] != "1")
    bad += ["silent case: unused deep line moved"] * (got["m4"] != "2" or got["m3"] != "3")
    bad += ["over-budget box 1 not refused"] * (load(text, 10)[0] != 1) + ["box 1 under budget refused"] * (load(text, 500)[0] != 0)
    t = Path(tempfile.mkdtemp(prefix="boxes-")) / "t.jsonl"
    t.write_text(json.dumps({"message": {"role": "assistant", "content": [{"type": "text", "text": "Alpha here"}]}}) + "\n{bad json\n", encoding="utf-8")
    bad += ["transcript text not read"] * (spoken(t) != "alpha here")
    for item in bad:
        print("  " + item)
    print("memory.boxes FAILED" if bad else "memory.boxes OK")
    return 1 if bad else 0


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if len(argv) < 3 or argv[0] not in ("load", "move"):
        print(__doc__)
        return 2
    path = Path(argv[1])
    if argv[0] == "load":
        code, said = load(path.read_text(encoding="utf-8"), int(argv[2]))
        print(said, end="" if code == 0 else "\n")
        return code
    new, moves = move(path.read_text(encoding="utf-8"), [spoken(Path(p)) for p in argv[2:]])
    path.write_text(new, encoding="utf-8")
    print("\n".join(moves) or "no line moved")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

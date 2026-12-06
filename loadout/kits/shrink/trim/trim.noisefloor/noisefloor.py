"""trim.noisefloor: says whether a trim's saving is bigger than the run-to-run gap, from two untrimmed transcripts.

    python -S -B .claude/hooks/noisefloor.py trim.quiet <transcript A> <transcript B> [--repo DIR]
    python -S -B .claude/hooks/noisefloor.py --selftest      proves it on temp transcripts; exit 0 means it works

A and B are two untrimmed runs of the same task. The trim is replayed over A's Bash results (trim.quiet's own reply
function, copied beside this script): bytes saved is what it would have cut from A's output. The gap is how far apart
A and B are in total tool-result bytes. Prints both numbers and the verdict: "real" when the saving is bigger than the
gap, "noise" otherwise. Only trim.quiet has a replay here; any other trim name is refused with a line saying so.
Why: card 225 of breed batch 03, bred from trim.quiet x noise-floor-run (a saving counts only past the gap a rerun of
the same task makes on its own). Parents: trim.quiet, noise-floor-run.
Cost every session: 0 at start; runs only when called. Measured: not measured. Deterministic: the same two files give
the same verdict every time.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "trim.quiet")]        # beside it, or in the source tree
import trim_quiet  # noqa: E402

TRIMS = {"trim.quiet": trim_quiet.reply}


def results(path: Path) -> list:
    """(command, stdout) for each tool result in a transcript; command is "" for a tool that is not Bash."""
    calls, out = {}, []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        content = (row.get("message") or {}).get("content") if isinstance(row, dict) else None
        for part in content if isinstance(content, list) else []:
            if not isinstance(part, dict):
                continue
            if part.get("type") == "tool_use":
                calls[part.get("id")] = (part.get("name"), (part.get("input") or {}).get("command", ""))
            if part.get("type") == "tool_result":
                text = part.get("content")
                if isinstance(text, list):
                    text = "".join(str(block.get("text", "")) for block in text if isinstance(block, dict))
                name, command = calls.get(part.get("tool_use_id"), ("", ""))
                out.append((command if name == "Bash" else "", str(text or "")))
    return out


def saved(reply, rows: list, repo: str) -> int:
    """Bytes the trim would have cut from the Bash results in rows."""
    cut = 0
    for command, text in rows:
        if not command:
            continue
        told = {"tool_name": "Bash", "tool_input": {"command": command}, "tool_response": {"stdout": text, "stderr": ""},
                "cwd": repo}
        answer = reply(told)
        if answer:
            new = answer["hookSpecificOutput"]["updatedToolOutput"]["stdout"]
            cut += len(text.encode()) - len(new.encode())
    return cut


def verdict(a: Path, b: Path, trim: str, repo: str = ".") -> tuple:
    rows_a, rows_b = results(a), results(b)
    cut = saved(TRIMS[trim], rows_a, repo)
    gap = abs(sum(len(t.encode()) for _, t in rows_a) - sum(len(t.encode()) for _, t in rows_b))
    return cut, gap, ("real" if cut > gap else "noise")


def main(argv: list) -> int:
    trim = argv[1]
    if trim not in TRIMS:
        print(f"noisefloor: no replay for {trim}; only {', '.join(TRIMS)} is measured here")
        return 2
    repo = argv[argv.index("--repo") + 1] if "--repo" in argv else "."
    cut, gap, said = verdict(Path(argv[2]), Path(argv[3]), trim, repo)
    print(f"{trim}: saved {cut} bytes, run-to-run gap {gap} bytes: {said}")
    return 0


def selftest() -> int:
    import contextlib
    import io
    import tempfile
    bad, top = [], Path(tempfile.mkdtemp())

    def run(name: str, command: str, lines: int, shift: int) -> Path:
        rows = []
        text = "".join(f"check {n} ok\n" for n in range(lines)) + f"all {lines} ok\n"
        rows.append({"message": {"content": [{"type": "tool_use", "id": "t1", "name": "Bash",
                                              "input": {"command": command}}]}})
        rows.append({"message": {"content": [{"type": "tool_result", "tool_use_id": "t1",
                                              "content": text + "x" * shift}]}})
        path = top / name
        path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
        return path

    a, b = run("a.jsonl", "python -S -B tool.py --selftest", 300, 0), run("b.jsonl", "python -S -B tool.py --selftest", 300, 4)
    cut, gap, said = verdict(a, b, "trim.quiet")
    bad += [f"a real saving was called {said}"] * (said != "real" or cut <= gap)
    plain_a, plain_b = run("c.jsonl", "ls -la", 300, 0), run("d.jsonl", "ls -la", 300, 3)
    cut, gap, said = verdict(plain_a, plain_b, "trim.quiet")
    bad += [f"a command the trim does not touch saved {cut} bytes"] * (cut != 0)
    bad += ["a command the trim does not touch was not called noise"] * (said != "noise")
    shown = io.StringIO()
    with contextlib.redirect_stdout(shown):
        code = main(["noisefloor.py", "trim.grep", str(a), str(b)])
    bad += ["an unknown trim was not refused"] * (code == 0 or "no replay" not in shown.getvalue())
    for item in bad:
        print("  " + item)
    print("trim.noisefloor FAILED" if bad else "trim.noisefloor OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(main(sys.argv))

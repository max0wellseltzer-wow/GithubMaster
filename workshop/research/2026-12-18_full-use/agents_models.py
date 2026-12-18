"""Per helper agent: model, tools and prompt size, from .claude/agents/*.md front matter (IDEAS.md #12, builder B).

    python -B workshop/research/2026-12-18_full-use/agents_models.py [<repo>]
    python -B workshop/research/2026-12-18_full-use/agents_models.py --selftest

A reader (no Edit/Write) on a model other than haiku is flagged CHEAPER?; a missing model line is flagged INHERITS
(the helper runs on the parent's model, the costliest default). Standard library only.
"""
import sys
import tempfile
from pathlib import Path


def rows(repo: Path) -> list:
    out = []
    for f in sorted((repo / ".claude" / "agents").glob("*.md")):
        text = f.read_text(encoding="utf-8", errors="replace")
        head = text.split("---")[1] if text.startswith("---") else ""
        meta = dict(l.split(":", 1) for l in head.splitlines() if ":" in l)
        meta = {k.strip(): v.strip() for k, v in meta.items()}
        tools = [t.strip() for t in meta.get("tools", "").split(",") if t.strip()]
        model = meta.get("model", "")
        flag = "INHERITS" if not model else "CHEAPER?" if not {"Edit", "Write"} & set(tools) and model != "haiku" else "ok"
        out.append((f.stem, model or "-", ",".join(tools) or "all", len(text.encode()), flag))
    return out


def selftest() -> int:
    d = Path(tempfile.mkdtemp()) / ".claude" / "agents"
    d.mkdir(parents=True)
    (d / "r.md").write_text("---\nname: r\ntools: Read, Grep\nmodel: sonnet\n---\nx\n", encoding="utf-8")
    (d / "w.md").write_text("---\nname: w\ntools: Read, Edit\n---\nx\n", encoding="utf-8")
    got = {r[0]: r[4] for r in rows(d.parent.parent)}
    ok = got == {"r": "CHEAPER?", "w": "INHERITS"}
    print("AGENTS MODELS OK" if ok else f"AGENTS MODELS FAILED {got}")
    return 0 if ok else 1


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    for name, model, tools, size, flag in rows(Path(sys.argv[1] if sys.argv[1:] else ".")):
        print(f"{name:14} model={model:7} bytes={size:5} {flag:8} tools={tools}")

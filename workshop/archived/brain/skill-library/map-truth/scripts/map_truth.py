"""List backticked paths in a text file that don't exist. Usage: map_truth.py FILE [BASE] | map_truth.py selftest"""
import pathlib, re, sys
def broken(file, base=None):
    file = pathlib.Path(file)
    roots = [file.parent] + ([pathlib.Path(base)] if base else [])
    out = []
    for m in re.findall(r"`([^`\s]+)`", file.read_text(encoding="utf8", errors="replace")):
        if ("/" in m or re.search(r"[.](md|py|ps1|json|toml|txt)$", m)) and not re.search(r"[<>*$]|^https?:", m):
            if not any((r / m.rstrip("/")).exists() for r in roots):
                out.append(m)
    return sorted(set(out))
if sys.argv[1:] == ["selftest"]:
    import tempfile
    d = pathlib.Path(tempfile.mkdtemp())
    (d / "real.md").write_text("x")
    (d / "map.md").write_text("`real.md` `gone.md` `word` `<name>/x.md`")
    assert broken(d / "map.md") == ["gone.md"]
    print("selftest passed")
else:
    b = broken(*sys.argv[1:])
    print(len(b), "broken")
    print("\n".join(b))

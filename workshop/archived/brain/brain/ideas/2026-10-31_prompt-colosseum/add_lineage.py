"""One-time: add the Colosseum's birth line to brain/_lineage.md, newest on top. Does nothing if it is already there."""
import pathlib

p = pathlib.Path(__file__).resolve().parents[2] / "_lineage.md"
text = p.read_text(encoding="utf8")
line = ("- 2026-10-31: `ideas/2026-10-31_prompt-colosseum/` budded from the video pwWBcsxEoLk in `library/` (Max: build on it, "
        "don't copy). Its prompt playoff_g2 was bred from the playoff arm; the trap exam came from reading how that prompt won.")
if "prompt-colosseum" not in text:
    L = text.split("\n")
    L.insert(2, line)
    p.write_text("\n".join(L), encoding="utf8", newline="\n")
print("\n".join(x[:110] for x in p.read_text(encoding="utf8").split("\n")[:4]))

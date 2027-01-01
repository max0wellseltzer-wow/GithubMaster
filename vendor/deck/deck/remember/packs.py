"""brain's fractal-memory packs (.fzm), reached from Deck: find by words across every pack, load one node.

    deck packs WORDS                  the best keys in all packs: pack, key, score, first line
    deck packs get PACK KEY...        those nodes, decoded
    deck packs peek PACK              the pack's core (L0 + L1): the cheap always-load part
    deck packs brace TASK             brain's best-matching thinking scaffold for a task

The packs are brain/fractal-memory/packs/*.fzm; brain's own fz.py reads them (loaded as a module, no new
process), so the format stays brain's. Where brain lives: config vars, DECK_BRAIN, next to deck, ~/brain.
"""
import glob
import importlib.util
import io
import os
import sys
from contextlib import redirect_stdout

from deck.run import runner

_FZ = None


def fz():
    """brain's fz.py as a module, or a clear error when brain is not on this machine."""
    global _FZ
    if _FZ is None:
        path = os.path.join(runner.repo_dir("brain"), "fractal-memory", "fz.py")
        if not os.path.isfile(path):
            raise RuntimeError(f"brain's fractal memory is not at {path} (set DECK_BRAIN or config vars.brain)")
        spec = importlib.util.spec_from_file_location("deck_brain_fz", path)
        mod = importlib.util.module_from_spec(spec)
        try:  # a brain mid-pull, or one needing a newer Python, is "brain not usable", never a crash in Deck
            spec.loader.exec_module(mod)
        except Exception as e:  # noqa: BLE001
            raise RuntimeError(f"brain's fz.py does not load ({type(e).__name__}: {e}); git pull in brain") from e
        _FZ = mod
    return _FZ


def packs() -> dict:
    root = os.path.join(runner.repo_dir("brain"), "fractal-memory", "packs")
    return {os.path.basename(p)[:-4]: p for p in sorted(glob.glob(os.path.join(glob.escape(root), "*.fzm")))}


_LOADED: dict = {}


def _load(path: str):
    st = os.stat(path)
    got = _LOADED.get(path)
    if not got or got[0] != (st.st_size, st.st_mtime_ns):
        got = _LOADED[path] = ((st.st_size, st.st_mtime_ns), fz().load(path), {})
    return got[1], got[2]


def find(words: str, top: int = 10, left_out: list | None = None) -> list:
    """fz.py find's score, across every pack: a word in the key counts 2, in the body 1.
    A pack that cannot be read (a pull in brain cut short) is named in left_out; none that can be read is an error."""
    w = [x.lower() for x in words.split() if x]
    m = fz()
    hits, every, bad = [], packs(), []
    for name, path in every.items():
        try:
            r, bodies = _load(path)
            for k in r["L2"]:
                body = bodies.get(k)
                if body is None:
                    body = bodies[k] = m.node(r, k)
                s = sum(2 * (x in k.lower()) + (x in body.lower()) for x in w)
                if s:
                    hits.append((s, name, k, m.first_line(body)))
        except Exception as e:  # noqa: BLE001
            bad.append(f"{name}.fzm ({type(e).__name__}: {str(e)[:80]})")
    if bad and len(bad) == len(every):
        raise RuntimeError(f"cannot read {', '.join(bad[:3])}; git pull in brain")
    if left_out is not None:
        left_out += bad
    hits.sort(key=lambda h: (-h[0], h[1], h[2]))
    return [{"score": s, "pack": p, "key": k, "first": f} for s, p, k, f in hits[:top]]


def _pack(name: str) -> str:
    got = packs()
    hit = got.get(name) or got.get(name.removesuffix(".fzm"))
    if not hit:
        raise KeyError(f"no pack {name}; packs: {', '.join(got) or 'none'}")
    return hit


def cli(a: list) -> int:
    import json
    as_json = "--json" in a
    a = [x for x in a if x != "--json"]
    if not a:
        print("deck packs WORDS | get PACK KEY... | peek PACK | brace TASK   packs: " + ", ".join(packs()))
        return 2
    if a[0] == "get" and len(a) >= 3:
        r, _b = _load(_pack(a[1]))
        for k in a[2:]:
            print(fz().node(r, k) if k in r["L2"] else f"NO KEY {k}")
        return 0
    if a[0] == "peek" and len(a) == 2:
        r, _b = _load(_pack(a[1]))
        print("\n".join(r["L0"] + r["L1"]))
        return 0
    if a[0] == "brace" and len(a) > 1:
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = fz().brace(" ".join(a[1:]))
        print(buf.getvalue().rstrip())
        return code or 0
    left_out: list = []
    hits = find(" ".join(a), left_out=left_out)
    if as_json:
        print(json.dumps(hits))
    else:
        print("\n".join(f"{h['pack']:14} {h['key']:42} {h['score']:3}  {h['first']}" for h in hits)
              or "(nothing in brain's packs matches)")
    if left_out:
        print(f"left out, cannot be read: {', '.join(left_out[:3])}; git pull in brain",
              file=sys.stderr if as_json else sys.stdout)
    return 0 if hits else 1

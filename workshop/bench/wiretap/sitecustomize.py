"""The tap wiretapGHM puts in a selftest's Python (PYTHONPATH + GHM_WIRETAP=<folder>). It writes down which code wrote
each .json/.jsonl file and with what shape, which code read it, and which keys that code then asked for. It changes no
answer: what json.loads gives back is still a dict (a subclass: code that asks `type(x) is dict` can tell, so wiretapGHM
runs a selftest that goes red under it again with GHM_WIRETAP_DEAF=1, which notes files but no keys). Silent on any fault of its own. Without GHM_WIRETAP it does nothing."""
import os
import sys


def _tap(out):
    import atexit
    import json
    import re

    root = os.environ.get("GHM_WIRETAP_ROOT", "")
    log = os.path.join(out, f"{os.getpid()}-{os.urandom(4).hex()}.jsonl")
    helpers = ("hookkit.py", "settings_merge.py", "sitecustomize.py", "hookd.py", "hookrun.py")
    busy, pending, last, told = [False], {}, {}, set()

    def who(depth):
        """The piece that acts: the innermost frame that is neither Python's own library nor a shared helper."""
        frame = sys._getframe(depth)
        while frame:
            name = frame.f_code.co_filename
            if name.endswith(".py") and not name.startswith("<") and not re.search(r"[\\/](lib|Lib)[\\/](python|json|site-)|[\\/]Lib[\\/]", name) \
                    and os.path.basename(name) not in helpers and "/lib/python" not in name:
                full = os.path.abspath(name)
                rel = os.path.relpath(full, root).replace("\\", "/") if root and full.startswith(root + os.sep) else "?" + os.path.basename(full)
                return rel, getattr(frame.f_code, "co_qualname", frame.f_code.co_name)
            frame = frame.f_back
        return "", ""

    def port(path):
        blur = lambda text: re.sub(r"[0-9a-f]{8,}|\d+", "#", text)                                  # noqa: E731
        folder = os.path.basename(os.path.dirname(path))
        return ("~" if folder.startswith("tmp") else blur(folder)) + "/" + blur(os.path.basename(path))

    def key(name, wide):
        plain = isinstance(name, str) and re.fullmatch(r"[A-Za-z_][\w\-]{0,30}", name) and not re.search(r"\d{3,}", name)
        return name if plain and not wide else "*"

    def shape(value, at, found, deep=0):
        if deep > 4:
            return found
        if isinstance(value, dict):
            for name, inner in value.items():
                here = at + "." + key(name, len(value) > 40)
                found.add(here)
                shape(inner, here, found, deep + 1)
        elif isinstance(value, list):
            for inner in value[:50]:
                shape(inner, at + "[]", found, deep + 1)
        return found

    def note(op, path, by, fn, keys=()):
        row = (op, port(path), by, fn, tuple(sorted(keys)))
        if by and row not in told:
            told.add(row)
            with open(log, "a", encoding="utf-8") as handle:
                handle.write(json.dumps(row) + "\n")

    def wrote(path, text, by, fn):
        found = set()
        try:
            rows = [text] if path.endswith(".json") else [ln for ln in text.splitlines() if ln.strip()][:300]
            for row in rows:
                shape(plain_loads(row), "", found)
        except (ValueError, RecursionError):
            return
        note("w", path, by, fn, found)

    def text_of(path):
        if os.path.getsize(path) > 400_000:
            return ""
        with open(path, encoding="utf-8", errors="replace") as handle:
            return handle.read()

    def settle():
        for path, (by, fn) in list(pending.items()):
            try:
                text = text_of(path)
            except OSError:
                continue
            if text.strip():
                del pending[path]
                wrote(path, text, by, fn)

    def hook(event, args):
        if busy[0] or event not in ("open", "os.rename", "os.remove", "os.rmdir", "shutil.rmtree", "subprocess.Popen"):
            return
        busy[0] = True
        try:
            settle()
            if event == "open" and isinstance(args[0], (str, bytes, os.PathLike)):
                path = os.path.abspath(os.fsdecode(args[0]))
                if path.endswith((".json", ".jsonl")):
                    by, fn = who(2)
                    writes = any(c in args[1] for c in "wax+") if isinstance(args[1], str) else bool((args[2] or 0) & 3)
                    if writes:
                        pending[path] = (by, fn)
                    else:
                        last[by] = (path, text_of(path) if os.path.isfile(path) else "")
                        note("r", path, by, fn)
            elif event == "os.rename":                       # save beside, then swap in: the usual safe write
                source, target = (os.path.abspath(os.fsdecode(a)) for a in args[:2])
                if target.endswith((".json", ".jsonl")) and os.path.isfile(source):
                    pending.pop(source, None)
                    wrote(target, text_of(source), *who(2))
        except Exception:
            pass
        finally:
            busy[0] = False

    class Heard(dict):
        """A dict that writes down the keys asked of it."""
        __slots__ = ("_from",)

        def _ask(self, name):
            try:
                if not busy[0]:
                    busy[0] = True
                    path, at = self._from
                    note("k", path, *who(3), [at + "." + key(name, len(self) > 40)])
            except Exception:
                pass
            finally:
                busy[0] = False

        def get(self, name, default=None):
            self._ask(name)
            return dict.get(self, name, default)

        def __getitem__(self, name):
            self._ask(name)
            return dict.__getitem__(self, name)

        def __contains__(self, name):
            self._ask(name)
            return dict.__contains__(self, name)

        def __reduce__(self):
            return dict, (dict(self),)

    def hear(value, path, at="", deep=0):
        if deep > 4:
            return value
        if isinstance(value, dict):
            made = Heard((name, hear(inner, path, at + "." + key(name, len(value) > 40), deep + 1)) for name, inner in value.items())
            made._from = (path, at)
            return made
        if isinstance(value, list):
            return [hear(inner, path, at + "[]", deep + 1) for inner in value]
        return value

    plain_loads = json.loads

    def loads(text, *args, **named):
        value = plain_loads(text, *args, **named)
        if not busy[0] and not named and isinstance(value, (dict, list)):
            by, _ = who(2)
            path, held = last.get(by, ("", ""))
            said = text.decode("utf-8", "replace") if isinstance(text, (bytes, bytearray)) else str(text)
            if path and said.strip() and said.strip() in held:       # not what came from stdin or a command since
                return hear(value, path)
        return value

    if not os.environ.get("GHM_WIRETAP_DEAF"):
        json.loads = loads
    sys.addaudithook(hook)

    def end():
        busy[0] = True
        settle()
    atexit.register(end)


if os.environ.get("GHM_WIRETAP"):
    try:
        _tap(os.environ["GHM_WIRETAP"])
    except Exception:
        pass

"""See a part run: its test is run with every call into the part's own functions written down, so a person can read what went
in and what came out instead of guessing from the code. Run by the workbench in a process of its own.

    python wb_watch.py run  OUT.json PART.py -- --selftest            the part, run as itself
    python wb_watch.py run  OUT.json PART.py -- -m pytest tests/...   a module, watched for calls into PART.py
    python wb_watch.py line OUT.json PART.py "expression"             one line of the person's own, asked of the loaded part

Only calls in this process are seen: a part that starts itself again as another program shows the calls of the first.
"""
from __future__ import annotations

import dis
import json
import os
import runpy
import sys
import threading
import time
from pathlib import Path

EACH = 4            # calls of one function kept whole; the rest are counted
LONG = 160


def short(thing) -> str:
    try:
        said = repr(thing)
    except Exception as error:
        said = f"<{type(thing).__name__}: {type(error).__name__}>"
    return said if len(said) <= LONG else said[:LONG - 20] + f" ... ({len(said)} letters)"


def blew_up(frame, arg) -> bool:
    """Whether a function ended by an error coming out of it. The profiler tells both that and `return None` as None; the
    step the function was on when it ended says which."""
    return arg is None and not dis.opname[frame.f_code.co_code[frame.f_lasti]].startswith(("RETURN", "YIELD", "RESUME"))


class Watcher:
    def __init__(self, target: Path):
        self.target, self.seen, self.order, self.known, self.off = os.path.normcase(str(target)), {}, [], {}, False

    def mine(self, code) -> bool:
        name = code.co_filename
        if name not in self.known:
            self.known[name] = os.path.normcase(os.path.realpath(name)) == self.target if name[:1] != "<" else False
        return self.known[name]

    def __call__(self, frame, event, arg):
        if self.off or event not in ("call", "return") or not self.mine(frame.f_code) or frame.f_code.co_name[0] == "<":
            return
        self.off = True                      # a repr may run the part's own code: that is not a call to write down
        try:
            code = frame.f_code
            row = self.seen.get(code)
            if row is None:
                row = self.seen[code] = {"name": code.co_qualname, "line": code.co_firstlineno, "count": 0, "secs": 0.0, "calls": [], "open": []}
                self.order.append(row)
            if event == "call":
                row["count"] += 1
                call = None
                if len(row["calls"]) < EACH:
                    names = code.co_varnames[:code.co_argcount + code.co_kwonlyargcount]
                    call = {"in": [[n, short(frame.f_locals.get(n))] for n in names if n not in ("self", "cls")], "out": None,
                            "from": frame.f_back.f_code.co_name if frame.f_back else ""}
                    row["calls"].append(call)
                row["open"].append((id(frame), call, time.perf_counter()))
            else:
                for i in range(len(row["open"]) - 1, -1, -1):
                    if row["open"][i][0] == id(frame):
                        _, call, began = row["open"].pop(i)
                        row["secs"] += time.perf_counter() - began
                        if call is not None:
                            call["out"] = "an error came out" if blew_up(frame, arg) else short(arg)
                        break
        finally:
            self.off = False


def main(argv: list) -> int:
    if len(argv) < 4 or argv[0] not in ("run", "line"):
        print(__doc__)
        return 2
    verb, out, part = argv[0], Path(argv[1]), Path(argv[2]).resolve()
    sys.path[0] = str(part.parent)                       # as when Python runs the part itself
    if verb == "line":
        import importlib.util
        spec = importlib.util.spec_from_file_location(part.stem, part)
        loaded = importlib.util.module_from_spec(spec)
        sys.modules[part.stem] = loaded
        spec.loader.exec_module(loaded)
        try:
            got = eval(compile(argv[3], "your line", "eval"), vars(loaded))
        except SyntaxError:
            exec(compile(argv[3], "your line", "exec"), vars(loaded))
            got = None
        out.write_text(json.dumps({"value": repr(got)[:20000], "type": type(got).__name__}), encoding="utf-8")
        return 0
    rest = argv[argv.index("--") + 1:]
    watcher, code = Watcher(part), 0
    sys.setprofile(watcher)
    threading.setprofile(watcher)
    try:
        if rest[:1] == ["-m"]:
            sys.argv = rest[1:]
            sys.path.insert(0, os.getcwd())
            runpy.run_module(rest[1], run_name="__main__", alter_sys=True)
        else:
            sys.argv = [str(part), *rest]
            runpy.run_path(str(part), run_name="__main__")
    except SystemExit as end:
        code = end.code if isinstance(end.code, int) else 0 if end.code is None else 1
    except BaseException:
        code = 1
        raise
    finally:
        sys.setprofile(None)
        rows = [{k: v for k, v in row.items() if k != "open"} | {"secs": round(row["secs"], 4)} for row in watcher.order]
        out.write_text(json.dumps({"code": code, "calls": rows}), encoding="utf-8")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

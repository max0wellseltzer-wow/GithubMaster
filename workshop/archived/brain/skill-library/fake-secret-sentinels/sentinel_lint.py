"""sentinel_lint - flag fake secrets in tests that are too short to be a reliable "never leaked" sentinel.

A leak test asserts the fake key is ABSENT from a URL, log line or message. With key "k" that assertion fails on the
word "markets" (a real false FAILED, transcript L427-L429). A sentinel must be long and distinctive
(FAKEKEY_9f3a1c...) so it cannot occur by chance. Flags, in Python test files:
  S-SHORT   a secret-named variable, keyword, dict key, setenv/environ value set to a string literal under --min chars
  S-ABSENT  `assert "<short literal>" not in ...` (an absence check on a short string passes or fails by chance)
Names that count as secret-named: key, secret, token, password, passwd, pwd, credential, auth, apikey (any case,
anywhere in the name). A line ending in `# sentinel-ok: <why>` is skipped.

    python sentinel_lint.py tests/ [more paths] [--min 8]     # exit 1 if anything is flagged
    python sentinel_lint.py --selftest
    from sentinel_lint import make_sentinel; make_sentinel("KEY")  ->  'FAKE_KEY_' + 12 hex chars
"""
from __future__ import annotations

import ast
import re
import secrets
import sys
from pathlib import Path

SECRETY = re.compile(r"(?i:api_?key|secret|token|passw|pwd|credential|bearer)|(?i:_key)$|[a-z]Key$")
OK_MARK = "# sentinel-ok:"


def make_sentinel(label: str = "KEY") -> str:
    """A fake secret that cannot occur by chance and does not look like any real provider's key."""
    return f"FAKE_{label.upper()}_{secrets.token_hex(6)}"


def _name(node) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Subscript):
        s = node.slice
        if isinstance(s, ast.Constant) and isinstance(s.value, str):
            return s.value
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return ""


def _short(node, minimum: int) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str) and 0 < len(node.value) < minimum:
        return node.value
    return None


def lint_source(src: str, path: str = "<src>", minimum: int = 8) -> list[tuple[str, int, str, str]]:
    try:
        tree = ast.parse(src)
    except SyntaxError as exc:
        return [(path, exc.lineno or 0, "S-SYNTAX", str(exc.msg))]
    lines = src.splitlines()
    out = []

    def add(node, code, msg):
        ln = getattr(node, "lineno", 0)
        if 0 < ln <= len(lines) and OK_MARK in lines[ln - 1]:
            return
        out.append((path, ln, code, msg))

    short_secrets: set[str] = set()       # short literals given to secret-named things in this file
    secret_names: set[str] = set()        # plain variable names bound to such a literal
    for node in ast.walk(tree):
        pairs = []
        if isinstance(node, ast.Assign):
            pairs = [(_name(t), node.value) for t in node.targets]
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            pairs = [(_name(node.target), node.value)]
        elif isinstance(node, ast.keyword) and node.arg:
            pairs = [(node.arg, node.value)]
        elif isinstance(node, ast.Dict):
            pairs = [(_name(k), v) for k, v in zip(node.keys, node.values) if k is not None]
        elif isinstance(node, ast.Call) and _name(node.func) in ("setenv", "setdefault", "putenv") and len(node.args) >= 2:
            pairs = [(_name(node.args[0]), node.args[1])]
        for name, value in pairs:
            v = _short(value, minimum)
            if v is not None and SECRETY.search(name or ""):
                short_secrets.add(v)
                if isinstance(node, ast.Assign):
                    secret_names.update(t.id for t in node.targets if isinstance(t, ast.Name))
                add(value, "S-SHORT", f"fake secret {name}={v!r} is {len(v)} chars; it can occur by chance in a "
                                      f"URL or message - use a sentinel like make_sentinel() (>= {minimum} chars)")
    for node in ast.walk(tree):          # absence checks on those short fake secrets (assert or inside all(...))
        if isinstance(node, ast.Compare) and any(isinstance(op, ast.NotIn) for op in node.ops):
            left = node.left
            hit = (isinstance(left, ast.Constant) and left.value in short_secrets) or (
                isinstance(left, ast.Name) and left.id in secret_names)
            if hit:
                add(node, "S-ABSENT", f"leak check `{ast.unparse(left)} not in ...` uses a short fake secret: it "
                                      f"passes or fails by chance (the 'k' in 'markets' false FAILED)")
    return sorted(out, key=lambda x: x[1])


def files_from(paths: list[str]) -> list[Path]:
    out = []
    for p in map(Path, paths):
        if p.is_dir():
            out += sorted(x for x in p.rglob("*.py") if "__pycache__" not in x.parts)
        elif p.suffix == ".py":
            out.append(p)
    return out


def _selftest() -> bool:
    ok: dict[str, bool] = {}

    def codes(src):
        return [c for _, _, c, _ in lint_source(src)]
    ok["short api_key assignment is S-SHORT"] = codes("api_key = 'k'\n") == ["S-SHORT"]
    ok["short keyword secret= is S-SHORT"] = codes("f(secret='abc')\n") == ["S-SHORT"]
    ok["short dict token is S-SHORT"] = codes("cfg = {'token': 'xy'}\n") == ["S-SHORT"]
    ok["short setenv value is S-SHORT"] = codes("monkeypatch.setenv('ALPACA_KEY', 'k')\n") == ["S-SHORT"]
    ok["short os.environ[...KEY] is S-SHORT"] = codes("os.environ['APCA_API_SECRET_KEY'] = 's'\n") == ["S-SHORT"]
    ok["leak check on the short fake key is S-ABSENT (the markets incident)"] = (
        codes("key_value = 'k'\napi_key = key_value\nAPI_KEY = 'k'\nassert 'k' not in url\n")
        == ["S-SHORT", "S-ABSENT"])
    ok["leak check via the variable name is S-ABSENT"] = codes("api_key = 'k'\nassert api_key not in url\n") == [
        "S-SHORT", "S-ABSENT"]
    ok["leak check inside all(...) is S-ABSENT"] = "S-ABSENT" in codes(
        "monkeypatch.setenv('TEST_KEY', 's3cr3t')\nassert all('s3cr3t' not in r for r in rows)\n")
    ok["ordinary short absence check is not flagged"] = codes("assert 'x' not in out\n") == []
    ok["author / key / mode names are not secret-named"] = codes("author = 'a'\nkey = 'k'\nauthor_kind = 'ai'\n") == []
    sent = make_sentinel()
    ok["make_sentinel is long and distinctive"] = len(sent) >= 20 and sent.startswith("FAKE_KEY_")
    ok["long sentinel passes"] = codes(f"api_key = '{sent}'\nassert '{sent}' not in url\n") == []
    ok["non-secret short names pass"] = codes("name = 'k'\nmode = 'ab'\nassert 'x' in y\n") == []
    ok["sentinel-ok waiver skips a line"] = codes("api_key = 'k'  # sentinel-ok: parser test\n") == []
    ok["--min is honoured"] = [c for _, _, c, _ in lint_source("token = 'abcdef'\n", minimum=4)] == []
    ok["markets incident reproduced: 'k' is in 'markets'"] = "k" in "https://data.example/markets?x=1"
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    minimum = 8
    if "--min" in argv:
        i = argv.index("--min")
        minimum = int(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    if not argv:
        print(__doc__)
        return 2
    found = []
    for f in files_from(argv):
        found += lint_source(f.read_text(encoding="utf-8", errors="replace"), str(f), minimum)
    for path, line, code, msg in found:
        print(f"{path}:{line}: {code} {msg}")
    print(f"SUMMARY: {len(found)} flagged")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())

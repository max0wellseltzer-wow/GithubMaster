"""terms_gate - a terms.lock for data sources plus a runtime refusal and a code scan (backs the terms-gate skill).

terms-reader produces a verdict on a vendor's terms. This tool makes the verdict binding:
  lock    record a source: verdict, the saved terms text's sha256, its hosts, the date read
  verify  every locked source: OK, TERMS-CHANGED (saved text no longer matches its sha, or a freshly saved copy
          differs), TERMS-MISSING, REFUSED (verdict does not allow use)
  scan    every http(s) host in string literals under a code tree: LOCKED, UNLOCKED-HOST (no lock entry),
          REFUSED-HOST (its source is not allowed); plus --deny words (e.g. kraken) anywhere in code
  require(name, lock)  - call at the top of an adapter; raises TermsRefused unless the source is allowed AND its
          saved terms still match the lock

    python terms_gate.py lock terms.lock binance --verdict ALLOWED --terms terms/binance_2026-10-15.txt --hosts api.binance.com
    python terms_gate.py verify terms.lock [--fresh binance=terms/binance_2026-11-01.txt]
    python terms_gate.py scan terms.lock tv-harvest --deny kraken,okx
    python terms_gate.py --selftest
    from terms_gate import require; require("binance", "terms.lock")

Verdicts that allow use: ALLOWED, ALLOWED WITH LIMITS, CONFIRMED (terms-reader's vocabulary). Everything else
(NOT ALLOWED, FORBIDDEN, UNCLEAR, NOT READ, BANNED) refuses. Paths in the lock are relative to the lock's folder.
Exit 0 when everything is OK / LOCKED and no deny word is found, else 1.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import tempfile
import time
from pathlib import Path

ALLOW = {"ALLOWED", "ALLOWED WITH LIMITS", "CONFIRMED"}
HOST = re.compile(r"""["']https?://([A-Za-z0-9.-]+)""")
CODE_EXT = {".py", ".js", ".ts", ".sh", ".bat", ".ps1", ".toml", ".yaml", ".yml", ".json", ".cfg", ".ini"}


class TermsRefused(RuntimeError):
    pass


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def load(lock: Path) -> dict:
    return json.loads(lock.read_text(encoding="utf-8")) if lock.exists() else {"sources": {}}


def lock_source(lock: Path, name: str, verdict: str, terms: str, hosts: list[str]) -> dict:
    data = load(lock)
    tp = lock.parent / terms
    data["sources"][name] = {"verdict": verdict.upper(), "terms_file": terms, "sha256": _sha(tp),
                             "hosts": [h.lower() for h in hosts], "read": time.strftime("%Y-%m-%d")}
    lock.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")
    return data["sources"][name]


def check_source(lock: Path, name: str, src: dict | None, fresh: Path | None = None) -> str:
    if src is None:
        return "UNLOCKED"
    if src["verdict"] not in ALLOW:
        return "REFUSED"
    tp = lock.parent / src["terms_file"]
    if not tp.is_file():
        return "TERMS-MISSING"
    if _sha(tp) != src["sha256"] or (fresh is not None and _sha(fresh) != src["sha256"]):
        return "TERMS-CHANGED"
    return "OK"


def require(name: str, lock: str | Path) -> None:
    lock = Path(lock)
    st = check_source(lock, name, load(lock)["sources"].get(name))
    if st != "OK":
        raise TermsRefused(f"data source {name!r} refused by {lock.name}: {st}")


def scan(lock: Path, root: Path, deny: list[str]) -> list[tuple[str, str, str]]:
    srcs = load(lock)["sources"]
    host_src = {h: n for n, s in srcs.items() for h in s["hosts"]}
    out = []
    for p in sorted(root.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in CODE_EXT or ".git" in p.parts:
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        rel = p.relative_to(root).as_posix()
        for i, line in enumerate(text.splitlines(), 1):
            for h in HOST.findall(line):
                h = h.lower()
                owner = host_src.get(h) or next((n for k, n in host_src.items() if h.endswith("." + k)), None)
                if owner is None:
                    out.append(("UNLOCKED-HOST", f"{rel}:{i}", h))
                elif srcs[owner]["verdict"] not in ALLOW:
                    out.append(("REFUSED-HOST", f"{rel}:{i}", f"{h} ({owner}: {srcs[owner]['verdict']})"))
            for w in deny:
                if re.search(rf"\b{re.escape(w)}\b", line, re.I):
                    out.append(("DENIED-NAME", f"{rel}:{i}", w))
    return out


def _selftest() -> bool:
    ok = True

    def t(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        (d / "terms").mkdir()
        (d / "terms" / "good.txt").write_bytes(b"You may use the API for research.\r\n")
        (d / "terms" / "bad.txt").write_text("No automated access.\n", encoding="utf-8")
        lock = d / "terms.lock"
        lock_source(lock, "good", "allowed", "terms/good.txt", ["api.good.com"])
        lock_source(lock, "bad", "FORBIDDEN", "terms/bad.txt", ["api.bad.com"])
        data = load(lock)
        t("allowed source verifies OK", check_source(lock, "good", data["sources"]["good"]) == "OK")
        t("forbidden source REFUSED", check_source(lock, "bad", data["sources"]["bad"]) == "REFUSED")
        try:
            require("good", lock)
            t("require passes an allowed source", True)
        except TermsRefused:
            t("require passes an allowed source", False)
        for nm in ("bad", "nobody"):
            try:
                require(nm, lock)
                t(f"require refuses {nm}", False)
            except TermsRefused:
                t(f"require refuses {nm}", True)
        (d / "terms" / "good.txt").write_bytes(b"You may use the API for research.\n")
        t("CRLF->LF re-save of the same terms still OK", check_source(lock, "good", data["sources"]["good"]) == "OK")
        fresh = d / "fresh.txt"
        fresh.write_text("You may use the API for personal, non-commercial research only.\n", encoding="utf-8")
        t("fresh copy with new wording -> TERMS-CHANGED",
          check_source(lock, "good", data["sources"]["good"], fresh) == "TERMS-CHANGED")
        (d / "terms" / "good.txt").write_text("edited\n", encoding="utf-8")
        t("edited saved terms -> TERMS-CHANGED", check_source(lock, "good", data["sources"]["good"]) == "TERMS-CHANGED")
        (d / "terms" / "good.txt").unlink()
        t("deleted saved terms -> TERMS-MISSING", check_source(lock, "good", data["sources"]["good"]) == "TERMS-MISSING")
        code = d / "src"
        code.mkdir()
        (code / "a.py").write_text('U = "https://api.good.com/v1"\nV = "https://eu.api.good.com/x"\n'
                                   'W = "https://api.bad.com/q"\nX = "https://other.io/z"\n# pull from Kraken later\n',
                                   encoding="utf-8")
        res = {(k, w.split(":")[-1]) for k, w, _ in scan(lock, code, ["kraken"])}
        t("locked host and its subdomain pass", ("UNLOCKED-HOST", "1") not in res and ("UNLOCKED-HOST", "2") not in res)
        t("host of a forbidden source -> REFUSED-HOST", ("REFUSED-HOST", "3") in res)
        t("unknown host -> UNLOCKED-HOST", ("UNLOCKED-HOST", "4") in res)
        t("deny word found case-insensitively", ("DENIED-NAME", "5") in res and len(res) == 3)
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    op, lock = argv[0], Path(argv[1])
    opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d  # noqa: E731
    if op == "lock":
        hosts = opt("--hosts", "")
        s = lock_source(lock, argv[2], opt("--verdict"), opt("--terms"), [h for h in hosts.split(",") if h])
        print(f"locked {argv[2]}: {s['verdict']} sha256 {s['sha256'][:12]} hosts {s['hosts']}")
        return 0
    if op == "verify":
        fresh = dict(kv.split("=", 1) for kv in argv[argv.index("--fresh") + 1:] if "=" in kv) if "--fresh" in argv else {}
        bad = 0
        for name, s in load(lock)["sources"].items():
            st = check_source(lock, name, s, Path(fresh[name]) if name in fresh else None)
            bad += st != "OK"
            print(f"{name:<20} {st:<14} {s['verdict']:<20} read {s['read']}")
        return 1 if bad else 0
    if op == "scan":
        res = scan(lock, Path(argv[2]), [w for w in opt("--deny", "").split(",") if w])
        for k, where, what in res:
            print(f"{k:<14} {where:<40} {what}")
        print(f"{len(res)} finding(s)")
        return 1 if res else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    sys.exit(main(sys.argv[1:]))

"""spore-handoff: a momentum THREAD.md plus the files a peer needs, sealed into ONE portable JSON spore.

python spore.py pack --thread THREAD.md [--root DIR] FILE ... > handoff.spore.json
python spore.py check handoff.spore.json          (hashes, size, portability - in memory, writes nothing)
python spore.py germinate handoff.spore.json      (unpacks into a NEW temp dir it creates, verifies, prints the path)
python spore.py --selftest

pack refuses a file that looks like it holds a secret (key shapes are matched; only the file NAME is printed),
caps each file at --max-kb (default 256) and the spore at --max-total-kb (default 2048), and records every
machine-specific absolute path found in the text (a drive's Users folder, /home/<name>/...) as a PORTABILITY
warning the receiver must re-map. Relative paths are taken against --root (default: common parent); '..' refused.
"""
import argparse, base64, hashlib, json, os, re, sys, tempfile
from datetime import datetime, timezone
from pathlib import Path

SECRET = re.compile(r"(sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----|"
                    r"xox[abp]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{30,})")
_U = "Users"   # kept apart so the source holds no literal user-folder path
MACHINE = re.compile(r"([A-Za-z]:\\" + _U + r"\\[^\\\s\"']+|/home/[^/\s\"']+|/" + _U + r"/[^/\s\"']+)")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def entry(path, rel, max_kb):
    b = Path(path).read_bytes()
    if len(b) > max_kb * 1024:
        raise ValueError(f"{rel}: {len(b)} bytes exceeds --max-kb {max_kb}")
    try:
        text = b.decode("utf-8")
    except UnicodeDecodeError:
        text = None
    if text is not None and SECRET.search(text):
        raise ValueError(f"{rel}: looks like it holds a secret - refused (content not shown)")
    e = {"rel": rel, "sha256": sha(b), "bytes": len(b)}
    if text is None:
        e["b64"] = base64.b64encode(b).decode("ascii")
    else:
        e["text"] = text
        e["machine_paths"] = sorted(set(MACHINE.findall(text)))[:20]
    return e


def pack(thread, files, root=None, max_kb=256, max_total_kb=2048):
    paths = [Path(f).resolve() for f in files]
    root = Path(root).resolve() if root else (Path(os.path.commonpath([str(p.parent) for p in paths])) if paths else Path.cwd())
    out = {"spore": 1, "created_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "thread": entry(thread, "THREAD.md", max_kb), "files": []}
    for p in paths:
        rel = os.path.relpath(p, root).replace("\\", "/")
        if rel.startswith(".."):
            raise ValueError(f"{p.name}: outside --root")
        out["files"].append(entry(p, rel, max_kb))
    total = len(json.dumps(out))
    if total > max_total_kb * 1024:
        raise ValueError(f"spore is {total} bytes > --max-total-kb {max_total_kb}")
    return out


def body(e):
    return base64.b64decode(e["b64"]) if "b64" in e else e["text"].encode("utf-8")


def check(spore):
    rep = []
    for e in [spore["thread"]] + spore["files"]:
        bad_rel = e["rel"].startswith(("/", "\\")) or ".." in Path(e["rel"]).parts or ":" in e["rel"]
        st = "UNSAFE-PATH" if bad_rel else ("OK" if sha(body(e)) == e["sha256"] else "CORRUPT")
        rep.append((e["rel"], st, e.get("machine_paths", [])))
    verdict = "VIABLE" if all(s == "OK" for _, s, _ in rep) else "DEAD"
    return verdict, rep


def germinate(spore, parent=None):
    verdict, rep = check(spore)
    if verdict != "VIABLE":
        return verdict, rep, None
    d = Path(tempfile.mkdtemp(prefix="spore_", dir=parent))
    for e in [spore["thread"]] + spore["files"]:
        t = d / e["rel"]
        t.parent.mkdir(parents=True, exist_ok=True)
        t.write_bytes(body(e))
        if sha(t.read_bytes()) != e["sha256"]:
            return "DEAD", rep, d
    return "GERMINATED", rep, d


def headline(spore, n=6):
    return [ln for ln in spore["thread"].get("text", "").splitlines() if ln.strip()][:n]


def _selftest():
    ok = True

    def ck(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        fake_home = "\\".join(["C:", _U, "someone"])
        (d / "THREAD.md").write_text(f"# Thread\nnext: score the forward ledger\nsee {fake_home}\\x.csv\n", encoding="utf-8")
        (d / "src").mkdir()
        (d / "src" / "a.py").write_bytes(b"print('hi')\r\n")
        (d / "blob.bin").write_bytes(bytes(range(256)))
        sp = pack(d / "THREAD.md", [d / "src" / "a.py", d / "blob.bin"], root=d)
        ck("pack holds thread + 2 files with relative paths", sorted(e["rel"] for e in sp["files"]) == ["blob.bin", "src/a.py"])
        ck("machine path recorded as portability warning", sp["thread"]["machine_paths"] == [fake_home])
        ck("check says VIABLE", check(json.loads(json.dumps(sp)))[0] == "VIABLE")
        v, rep, g = germinate(sp, parent=td)
        ck("germinate restores exact bytes (CRLF and binary kept)", v == "GERMINATED" and (g / "src" / "a.py").read_bytes() == b"print('hi')\r\n"
           and (g / "blob.bin").read_bytes() == bytes(range(256)))
        bad = json.loads(json.dumps(sp))
        bad["files"][0]["text"] = bad["files"][0].get("text", "x") + "tamper"
        if "b64" in bad["files"][0]:
            bad["files"][0]["b64"] = base64.b64encode(b"tamper").decode()
        ck("tampered file is CORRUPT and spore DEAD", check(bad)[0] == "DEAD" and germinate(bad, parent=td)[2] is None)
        evil = json.loads(json.dumps(sp))
        evil["files"][0]["rel"] = "../../escape.txt"
        ck("'..' path is UNSAFE-PATH", any(s == "UNSAFE-PATH" for _, s, _ in check(evil)[1]))
        (d / "creds.txt").write_text("token = ghp_" + "a" * 36 + "\n", encoding="utf-8")
        try:
            pack(d / "THREAD.md", [d / "creds.txt"], root=d)
            ck("secret-shaped file refused", False)
        except ValueError as e:
            ck("secret-shaped file refused without echoing it", "ghp_" not in str(e))
        try:
            pack(d / "THREAD.md", [d / "blob.bin"], root=d, max_kb=0)
            ck("size cap enforced", False)
        except ValueError:
            ck("size cap enforced", True)
    return ok


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", nargs="?", choices=["pack", "check", "germinate"])
    ap.add_argument("files", nargs="*")
    ap.add_argument("--thread")
    ap.add_argument("--root")
    ap.add_argument("--max-kb", type=int, default=256)
    ap.add_argument("--max-total-kb", type=int, default=2048)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if a.cmd == "pack":
        if not a.thread:
            ap.error("pack needs --thread THREAD.md")
        try:
            print(json.dumps(pack(a.thread, a.files, a.root, a.max_kb, a.max_total_kb), indent=1))
        except ValueError as e:
            print(f"REFUSED: {e}", file=sys.stderr)
            return 2
        return 0
    if a.cmd in ("check", "germinate") and a.files:
        sp = json.loads(Path(a.files[0]).read_text(encoding="utf-8"))
        if a.cmd == "check":
            v, rep, d = (*check(sp), None)
        else:
            v, rep, d = germinate(sp)
        for rel, st, mp in rep:
            print(f"  {st:<11} {rel}" + (f"   PORTABILITY: re-map {mp}" if mp else ""))
        print("thread headline:\n    " + "\n    ".join(headline(sp)))
        print(f"VERDICT {v}" + (f" at {d}" if d else ""))
        return 0 if v in ("VIABLE", "GERMINATED") else 2
    ap.error("use pack, check or germinate")


if __name__ == "__main__":
    sys.exit(main())

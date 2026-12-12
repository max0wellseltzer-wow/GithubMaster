"""pack_build.py - build a curated sub-plugin (one "tier") from the user library, scrubbed and gated.

The library holds about 750 skills; a plugin that ships all of them would blow a stranger's listing budget (research
note C, 2026-10-25: thematic packs of 10-30 skills, the long tail off by default). So a pack is a named tier in
`pack_tiers.json` beside this file: a description, keywords and the skill folders it takes. The builder copies those
folders out of the library, scrubs every text file of this machine's traces, refuses to write if anything secret-shaped
or owner-shaped is left, and writes the plugin manifests.

    python pack_build.py --tier science-personas --out DIR                 dry run (default): what it would write, the gate's verdict
    python pack_build.py --tier science-personas --out DIR --write         writes; DIR must be new or empty
         [--src ~/.claude/skills] [--owner NAME] [--workspace PATH] [--tiers FILE] [--version 0.1.0] [--publisher HANDLE]
    python pack_build.py --selftest
    python pack_build.py --suggest [--ledger FILE] [--index INDEX.md] [--exclude-plugin plugin.json]... [--top 30] [--min-score 1]
         a candidate tier from what this machine's sessions really used (the Maestro ledger: READ rows, RATE useful,
         FIT works, TRY rows; evidence = useful*3 + works*2 + read + try; the Maestro's own picks are shown, not
         counted), grouped by skills-index family, minus the skills already in a tier or in an excluded plugin.
         Prints only; the tier it suggests is written by hand into pack_tiers.json.

Copied: every file under each skill folder except `__pycache__/`, `state/`, `.ruff_cache/`, `synced/` and `*.pyc`.
Scrubbed, in every text file (the same rules as skill-maestro's scrub.py, so the two agree): the home folder in any
spelling -> `~`; the workspace root -> `<workspace>`; the owner's name as a whole word -> "the user"; any e-mail
address -> `<email>`. Binary files are copied unchanged and not gated.

The gate runs on the scrubbed text and refuses the whole build (exit 3, nothing written) when a file still carries
a key shape (the provider prefixes staged-secret-scan knows, or a private key block), an e-mail address, the owner's
name, or the home folder. It prints every hit as `file:line  what`, so the fix is a text edit in the library, never
in the pack.

Written with --write: `<out>/skills/<skill>/...`, `<out>/.claude-plugin/plugin.json` (name = tier, version 0.1.0
unless --version, the tier's description and keywords, the `./skills/...` list), `<out>/.claude-plugin/marketplace.json`
(one plugin, source "./"), `<out>/README.md` (the tier's description, the install lines with the publisher's handle
from `--publisher` or the tier's "publisher", the skill table with the first sentence of each skill's description),
and `<out>/LICENSE` (the MIT text over the tier's "copyright" line, when the tier has one).
Publishing the folder anywhere is the owner's decision; this tool only builds it.

Pure standard library. Exit 0 built or dry-run clean, 2 bad arguments or a missing skill, 3 the gate refused,
4 --write into a folder that is not empty.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TIERS = HERE / "pack_tiers.json"
SKIP_DIRS = {"__pycache__", "state", ".ruff_cache", "synced", ".pytest_cache"}
SKIP_SUFFIX = {".pyc"}
TEXT_SUFFIX = {".md", ".py", ".json", ".jsonl", ".txt", ".yml", ".yaml", ".toml", ".csv", ".tsv", ".cfg", ".ini", ".bat", ".ps1", ".sh"}
SEP = r"(?:\\|/)"
EMAIL_RX = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
# Key patterns are assembled from pieces so that this file does not match itself (and no guard reads it as a key);
# the same device staged_scan.py uses.
_AWS = "AK" + "IA"
_GH = "gh" + "p_"
_SK = "sk" + "-"
_PK = "PRIVATE " + "KEY"
KEY_RX = [
    (re.compile(r"\b" + _SK + r"[A-Za-z0-9_-]{20,}"), "key shape " + _SK),
    (re.compile(r"\b" + _GH + r"[A-Za-z0-9]{30,}"), "key shape " + _GH),
    (re.compile(r"\b" + _AWS + r"[0-9A-Z]{16}\b"), "key shape " + _AWS),
    (re.compile(r"BEGIN (?:[A-Z]+ )?" + _PK), "private key block"),
]


def _path_rx(p: str) -> str:
    """A regex for path `p` in either separator, any drive-letter case, or the Git Bash form (/c/Users/...)."""
    p = p.replace("\\", "/").rstrip("/")
    m = re.match(r"^([A-Za-z]):/(.*)$", p)
    if m:
        drive, rest = m.group(1), m.group(2)
        body = SEP.join(re.escape(x) for x in rest.split("/") if x)
        return rf"(?:[{drive.upper()}{drive.lower()}]:{SEP}|/{drive.lower()}/){body}"
    return SEP.join(re.escape(x) for x in p.split("/") if x)


def build_rules(home: Path, workspace: str | None, owner: str | None) -> list[tuple[re.Pattern, str]]:
    rules: list[tuple[str, str]] = [(_path_rx(str(home)), "~")]
    if workspace:
        rules.append((_path_rx(workspace), "<workspace>"))
    if owner:
        rules.append((r"\b" + re.escape(owner) + r"'s\b", "the user's"))
        rules.append((r"\b" + re.escape(owner) + r"\b", "the user"))
    rules.append((EMAIL_RX.pattern, "<email>"))
    return [(re.compile(rx), rep) for rx, rep in rules]


def scrub_text(s: str, rules: list[tuple[re.Pattern, str]]) -> str:
    for rx, rep in rules:
        s = rx.sub(rep, s)
    return s


def gate(text: str, rel: str, home: Path, owner: str | None) -> list[str]:
    """Every line that still carries something that must not leave: `file:line  what`."""
    hits: list[str] = []
    home_rx = re.compile(_path_rx(str(home)))
    owner_rx = re.compile(r"\b" + re.escape(owner) + r"\b") if owner else None
    for i, line in enumerate(text.split("\n"), 1):
        for rx, what in KEY_RX:
            if rx.search(line):
                hits.append(f"{rel}:{i}  {what}")
        if EMAIL_RX.search(line):
            hits.append(f"{rel}:{i}  e-mail address")
        if home_rx.search(line):
            hits.append(f"{rel}:{i}  home folder path")
        if owner_rx and owner_rx.search(line):
            hits.append(f"{rel}:{i}  the owner's name")
    return hits


def load_tiers(path: Path = TIERS) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    return {k: v for k, v in data.items() if not k.startswith("_")}


def collect(src: Path, skills: list[str]) -> tuple[list[tuple[Path, str]], list[str]]:
    """(source file, path relative to the pack) for every file that is copied; and the skills not found."""
    files: list[tuple[Path, str]] = []
    missing: list[str] = []
    for name in skills:
        folder = src / name
        if not (folder / "SKILL.md").is_file():
            missing.append(name)
            continue
        for p in sorted(folder.rglob("*")):
            if not p.is_file() or p.suffix in SKIP_SUFFIX:
                continue
            if any(part in SKIP_DIRS for part in p.relative_to(folder).parts[:-1]):
                continue
            files.append((p, "skills/" + p.relative_to(src).as_posix()))
    return files, missing


MIT_TEXT = """MIT License

Copyright (c) {holder}

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""


def blurb(skill_md: str, limit: int = 160) -> str:
    """The first sentence of a SKILL.md's frontmatter description, at most `limit` characters; "" when it has none."""
    m = re.search(r"^description:\s*(.+?)$", skill_md, re.M)
    if not m:
        return ""
    d = m.group(1).strip().strip("'\"")
    if d.startswith(">") or d.startswith("|"):
        return ""
    first = re.split(r"(?<=[.!?])\s", d, maxsplit=1)[0].strip()
    if len(first) > limit:
        first = first[: limit - 3].rstrip() + "..."
    return first.replace("|", "/")


def manifests(tier: str, spec: dict, skills: list[str], version: str, blurbs: dict[str, str] | None = None,
              publisher: str | None = None) -> dict[str, str]:
    blurbs = blurbs or {}
    publisher = publisher or spec.get("publisher") or "<owner>"
    plugin = {
        "name": tier,
        "version": version,
        "description": spec.get("description", ""),
        "author": {"name": publisher},
        "license": "MIT",
        "keywords": spec.get("keywords", []),
        "skills": [f"./skills/{s}" for s in skills],
    }
    market = {
        "name": tier,
        "owner": {"name": publisher},
        "description": spec.get("description", ""),
        "plugins": [{"name": tier, "source": "./", "description": spec.get("description", "")}],
    }
    rows = "\n".join(f"| `{s}` | {blurbs.get(s) or f'see `skills/{s}/SKILL.md`'} |" for s in skills)
    copyright_line = spec.get("copyright", "")
    license_para = (f"## License\n\nMIT; see `LICENSE`. {copyright_line}\n\n" if copyright_line else "")
    readme = (f"# {tier} (Claude Code plugin package, v{version})\n\n{spec.get('description', '')}\n\n"
              f"## Install\n\n```\n/plugin marketplace add {publisher}/{tier}\n/plugin install {tier}@{tier}\n```\n\n"
              f"By hand: copy every folder under `skills/` into `~/.claude/skills/`.\n\n"
              f"## Skills ({len(skills)})\n\n| skill | what it is for |\n|---|---|\n{rows}\n\n"
              f"{license_para}"
              f"Built by `pack_build.py` from the maintainer's library; every text file was scrubbed of the maintainer's "
              f"machine and checked before it was written.\n")
    files = {".claude-plugin/plugin.json": json.dumps(plugin, indent=2) + "\n",
             ".claude-plugin/marketplace.json": json.dumps(market, indent=2) + "\n",
             "README.md": readme}
    if copyright_line:
        files["LICENSE"] = MIT_TEXT.format(holder=copyright_line)
    return files


def build(tier: str, out: Path, src: Path, write: bool, home: Path, workspace: str | None, owner: str | None,
          tiers_file: Path = TIERS, version: str = "0.1.0", log=print, publisher: str | None = None) -> int:
    tiers = load_tiers(tiers_file)
    if tier not in tiers:
        log(f"PACK: no tier {tier!r} in {tiers_file}; tiers: {', '.join(sorted(tiers)) or '(none)'}")
        return 2
    spec = tiers[tier]
    skills = list(spec.get("skills", []))
    files, missing = collect(src, skills)
    if missing:
        log(f"PACK: {len(missing)} skill(s) not in {src}: {', '.join(missing)}")
        return 2
    rules = build_rules(home, workspace, owner)
    out_files: dict[str, bytes] = {}
    hits: list[str] = []
    scrubbed = 0
    for p, rel in files:
        raw = p.read_bytes()
        if p.suffix.lower() in TEXT_SUFFIX:
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                out_files[rel] = raw
                continue
            new = scrub_text(text, rules)
            if new != text:
                scrubbed += 1
            hits.extend(gate(new, rel, home, owner))
            out_files[rel] = new.encode("utf-8")
        else:
            out_files[rel] = raw
    blurbs = {s: blurb(out_files[f"skills/{s}/SKILL.md"].decode("utf-8", "replace")) for s in skills
              if f"skills/{s}/SKILL.md" in out_files}
    for rel, text in manifests(tier, spec, skills, version, blurbs, publisher).items():
        hits.extend(gate(text, rel, home, owner))
        out_files[rel] = text.encode("utf-8")
    total = sum(len(b) for b in out_files.values())
    log(f"PACK {tier}: {len(skills)} skills, {len(out_files)} files, {total / 1024:.0f} KB; {scrubbed} file(s) scrubbed; "
        f"out {out}" + ("" if write else " (dry run: nothing written)"))
    if hits:
        for h in hits:
            log("  REFUSED " + h)
        log(f"PACK: the gate refused ({len(hits)} line(s) above); fix the library text, nothing was written")
        return 3
    log("  GATE clean: no key shapes, e-mail addresses, home paths or owner names in the pack")
    if not write:
        for rel in list(out_files)[:8]:
            log("  would write " + rel)
        if len(out_files) > 8:
            log(f"  ... and {len(out_files) - 8} more")
        return 0
    if out.exists() and any(out.iterdir()):
        log(f"PACK: {out} is not empty; --write only fills a new or empty folder")
        return 4
    for rel, data in out_files.items():
        dest = out / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    log(f"  wrote {len(out_files)} files; next: `claude plugin validate {out}`")
    return 0


LEDGER = Path.home() / ".claude" / "skill-maestro-state" / "ledger.jsonl"
WEIGHTS = {"useful": 3, "works": 2, "read": 1, "try": 1}   # a person's rating, a judged fit, a read, a run on a subject
_FAM_HEAD = re.compile(r"^## (.+?) \((\d+)\)\s*$")
_FAM_SKILL = re.compile(r"^- \*\*([a-z0-9][a-z0-9-]*)\*\*")
_FAM_ENGINE = re.compile(r"lenses on ([a-z0-9][a-z0-9-]*)")


def ledger_evidence(ledger: Path) -> tuple[dict[str, dict[str, int]], int]:
    """Per skill: READ rows, RATE useful, FIT works, TRY rows, and SCORE picks (chosen; shown, never counted)."""
    ev: dict[str, dict[str, int]] = {}
    n = 0

    def bump(skill: str, key: str) -> None:
        if not isinstance(skill, str) or not skill:
            return
        ev.setdefault(skill, {"useful": 0, "works": 0, "read": 0, "try": 0, "chosen": 0})[key] += 1

    if not ledger.is_file():
        return ev, 0
    for line in ledger.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except Exception:
            continue
        if not isinstance(r, dict):
            continue
        n += 1
        k, s = r.get("kind"), r.get("skill")
        if k == "READ":
            bump(s, "read")
        elif k == "RATE" and r.get("rating") == "useful":
            bump(s, "useful")
        elif k == "FIT" and r.get("verdict") == "works":
            bump(s, "works")
        elif k == "TRY":
            bump(s, "try")
        elif k == "SCORE":
            for s2 in r.get("chosen") or []:
                bump(s2, "chosen")
    return ev, n


def family_map(index: Path | None) -> tuple[dict[str, str], dict[str, str]]:
    """skills-index's INDEX.md -> {skill: family}, {family: engine skill} for families written 'lenses on X'."""
    fam: dict[str, str] = {}
    engine: dict[str, str] = {}
    if not index or not index.is_file():
        return fam, engine
    cur = None
    for line in index.read_text(encoding="utf-8", errors="replace").splitlines():
        m = _FAM_HEAD.match(line)
        if m:
            cur = m.group(1)
            e = _FAM_ENGINE.search(cur)
            if e:
                engine[cur] = e.group(1)
            continue
        m = _FAM_SKILL.match(line)
        if m and cur:
            fam.setdefault(m.group(1), cur)
    return fam, engine


def suggest(ledger: Path, src: Path, tiers: dict, index: Path | None, exclude: set[str], top: int, min_score: int,
            log=print) -> list[dict]:
    """Print a candidate tier from what this machine's sessions really read, ran, judged and rated. Writes nothing."""
    ev, n = ledger_evidence(ledger)
    in_tiers = {s for name, spec in tiers.items() if not name.startswith("_") and isinstance(spec, dict)
                for s in spec.get("skills", [])}
    fam, engine = family_map(index)
    rows, dropped_tier, dropped_plugin, missing = [], [], [], []
    for skill, c in ev.items():
        score = sum(WEIGHTS[k] * c[k] for k in WEIGHTS)
        if score < min_score:
            continue
        if skill in in_tiers:
            dropped_tier.append(skill)
            continue
        if skill in exclude:
            dropped_plugin.append(skill)
            continue
        if not (src / skill / "SKILL.md").is_file():
            missing.append(skill)
            continue
        rows.append({"skill": skill, "score": score, "family": fam.get(skill, "(not in the index)"), **c})
    rows.sort(key=lambda r: (-r["score"], -r["useful"], -r["works"], -r["read"], -r["try"], r["skill"]))
    evidenced = sum(1 for c in ev.values() if sum(WEIGHTS[k] * c[k] for k in WEIGHTS) >= 1)
    log(f"SUGGEST: {ledger} ({n} rows): {evidenced} skills with READ, RATE useful, FIT works or TRY evidence; "
        f"{len(rows)} candidates after dropping {len(dropped_tier)} already in a tier, {len(dropped_plugin)} in an "
        f"excluded plugin, {len(missing)} not under {src}")
    for label, lst in (("already in a tier", dropped_tier), ("in an excluded plugin", dropped_plugin), ("not under --src", missing)):
        if lst:
            log(f"  dropped ({label}): " + ", ".join(sorted(lst)))
    weights = " + ".join(f"{k}*{v}" for k, v in WEIGHTS.items())
    log(f"CANDIDATE TIER (top {top} by evidence = {weights}; 'chosen' is the Maestro's own pick count, shown, not counted):")
    log("  score useful works read  try chosen  skill                             family")
    for r in rows[:top]:
        log(f"  {r['score']:5d} {r['useful']:6d} {r['works']:5d} {r['read']:4d} {r['try']:4d} {r['chosen']:6d}  {r['skill']:32s} {r['family']}")
    by_fam: dict[str, list[dict]] = {}
    for r in rows:
        by_fam.setdefault(r["family"], []).append(r)
    log("BY FAMILY (families with 3 or more candidates; a family 'lenses on X' needs X in the same pack):")
    for f, lst in sorted(by_fam.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        if len(lst) < 3:
            continue
        need = engine.get(f)
        extra = f" (needs {need}{'' if (src / need / 'SKILL.md').is_file() else ', NOT under --src'})" if need else ""
        log(f"  {f}: {len(lst)}{extra}: " + ", ".join(r["skill"] for r in lst))
    log("Nothing written. To make a pack: add a tier to pack_tiers.json with these skills, then "
        "pack_build.py --tier NAME --out DIR (dry run), and publishing it is the owner's decision.")
    return rows


def _selftest() -> bool:
    ok: dict[str, bool] = {}
    # fixtures are assembled at run time so this file holds no key shape (fake-secret-sentinels)
    fake_sk = _SK + "abcdefghijklmnopqrstuvwxyz0123"
    fake_aws = _AWS + "ABCDEFGHIJKLMNOP"
    fake_pk = "-----BEGIN RSA " + _PK + "-----"
    mail = "owner" + "@" + "example.com"
    with tempfile.TemporaryDirectory() as td:
        T = Path(td)
        home = T / "Users" / "Owner"
        src = home / ".claude" / "skills"
        ws = T / "Work"
        (src / "alpha").mkdir(parents=True)
        (src / "alpha" / "SKILL.md").write_text(
            "---\nname: alpha\ndescription: Splits a thing in two. Use it when a thing is whole.\n---\nOwner's skill. Lives in " + str(ws) + " and " + str(home / ".claude") +
            ". Mail " + mail + ". Owner says hi; owner (lower case) stays.\n", encoding="utf-8")
        (src / "alpha" / "tool.py").write_text("print('x')\n", encoding="utf-8")
        (src / "alpha" / "__pycache__").mkdir()
        (src / "alpha" / "__pycache__" / "tool.cpython-312.pyc").write_bytes(b"\x00")
        (src / "alpha" / "state").mkdir()
        (src / "alpha" / "state" / "ledger.jsonl").write_text("{}\n", encoding="utf-8")
        (src / "alpha" / "icon.png").write_bytes(b"\x89PNG\r\n" + str(home).encode() + b"\x00")
        (src / "beta").mkdir()
        (src / "beta" / "SKILL.md").write_text("---\nname: beta\n---\nclean\n", encoding="utf-8")
        (src / "gamma").mkdir()
        (src / "gamma" / "SKILL.md").write_text("---\nname: gamma\n---\ntoken " + fake_sk + "\n", encoding="utf-8")
        tiers = T / "tiers.json"
        tiers.write_text(json.dumps({"_about": "x", "good": {"description": "d", "keywords": ["k"], "skills": ["alpha", "beta"],
                                              "publisher": "pub-handle", "copyright": "2026 pub-handle (selection); upstream (c) Someone"},
                                     "leaky": {"skills": ["gamma"]}, "lost": {"skills": ["nope"]}}), encoding="utf-8")
        lines: list[str] = []
        kw = dict(src=src, home=home, workspace=str(ws), owner="Owner", tiers_file=tiers, log=lines.append)

        out = T / "out_dry"
        rc = build("good", out, write=False, **kw)
        ok["dry run clean"] = rc == 0 and not out.exists() and any("GATE clean" in l for l in lines)
        ok["caches and state skipped"] = not any("__pycache__" in l or "state/" in l for l in lines) and any("tool.py" in l for l in lines)

        lines.clear()
        out = T / "out"
        rc = build("good", out, write=True, **kw)
        md = (out / "skills" / "alpha" / "SKILL.md").read_text(encoding="utf-8")
        ok["write builds the tree"] = rc == 0 and (out / "skills" / "beta" / "SKILL.md").is_file() and (out / "skills" / "alpha" / "tool.py").is_file()
        ok["home -> ~"] = re.search(r"~[\\/]\.claude", md) is not None and str(home) not in md
        ok["workspace -> <workspace>"] = "<workspace>" in md and str(ws) not in md
        ok["owner -> the user"] = "the user's skill" in md and "the user says hi" in md and "owner (lower case)" in md
        ok["e-mail -> <email>"] = "<email>" in md and "example.com" not in md
        ok["pyc, state not copied"] = not (out / "skills" / "alpha" / "state").exists() and not list((out / "skills").rglob("*.pyc"))
        ok["binary copied unchanged"] = (out / "skills" / "alpha" / "icon.png").read_bytes() == (src / "alpha" / "icon.png").read_bytes()
        pj = json.loads((out / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        ok["plugin.json"] = pj["name"] == "good" and pj["version"] == "0.1.0" and pj["skills"] == ["./skills/alpha", "./skills/beta"] and pj["keywords"] == ["k"] and pj["author"] == {"name": "pub-handle"}
        mj = json.loads((out / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
        ok["marketplace.json"] = (mj["plugins"][0]["source"] == "./" and mj["plugins"][0]["name"] == "good"
                                  and mj["owner"] == {"name": "pub-handle"})
        readme = (out / "README.md").read_text(encoding="utf-8")
        ok["README lists the skills"] = "| `alpha` |" in readme
        ok["README blurb is the first sentence"] = "| `alpha` | Splits a thing in two. |" in readme and "| `beta` | see `skills/beta/SKILL.md` |" in readme
        ok["README install line carries the publisher"] = "/plugin marketplace add pub-handle/good" in readme and "<owner>" not in readme
        lic = (out / "LICENSE").read_text(encoding="utf-8")
        ok["LICENSE is MIT over the tier's copyright line"] = lic.startswith("MIT License") and "Copyright (c) 2026 pub-handle (selection); upstream (c) Someone" in lic
        ok["--publisher overrides the tier"] = "/plugin marketplace add other/good" in manifests("good", {"publisher": "pub-handle"}, ["alpha"], "0.1.0", publisher="other")["README.md"]
        ok["no copyright line, no LICENSE"] = "LICENSE" not in manifests("t", {}, ["alpha"], "0.1.0") and "<owner>/t" in manifests("t", {}, ["alpha"], "0.1.0")["README.md"]
        ok["blurb edge cases"] = (blurb("---\nname: x\n---\n") == "" and blurb("---\ndescription: >\n  folded\n---\n") == ""
                                  and blurb("---\ndescription: 'Quoted one. Two.'\n---\n") == "Quoted one."
                                  and blurb("---\ndescription: " + "w" * 200 + "\n---\n").endswith("...")
                                  and len(blurb("---\ndescription: " + "w" * 200 + "\n---\n")) == 160)

        lines.clear()
        rc = build("good", out, write=True, **kw)
        ok["refuses a non-empty folder"] = rc == 4

        lines.clear()
        out2 = T / "out_leaky"
        rc = build("leaky", out2, write=True, **kw)
        ok["gate refuses a key shape, writes nothing"] = rc == 3 and not out2.exists() and any(
            "gamma/SKILL.md:4  key shape " + _SK in l for l in lines)

        lines.clear()
        ok["missing skill is exit 2"] = build("lost", T / "o3", write=False, **kw) == 2 and any("nope" in l for l in lines)
        lines.clear()
        ok["unknown tier is exit 2"] = build("zeta", T / "o4", write=False, **kw) == 2

        # the gate catches what the scrubber cannot fix: a key shape passes the scrubber untouched and is named by line
        hits = gate("fine\n" + fake_aws + " here\n" + fake_pk + "\n", "f.md", home, "Owner")
        ok["gate names file:line"] = hits == ["f.md:2  key shape " + _AWS, "f.md:3  private key block"]

        # --suggest: a ledger of what was read, run, judged and rated -> a candidate tier, grouped by index family
        (src / "delta").mkdir()
        (src / "delta" / "SKILL.md").write_text("---\nname: delta\n---\n", encoding="utf-8")
        (src / "eng").mkdir()
        (src / "eng" / "SKILL.md").write_text("---\nname: eng\n---\n", encoding="utf-8")
        led = T / "ledger.jsonl"
        led.write_text("\n".join([
            json.dumps({"kind": "READ", "run": "r1", "skill": "alpha", "sha": "x", "t": 1}),
            json.dumps({"kind": "RATE", "run": "r1", "skill": "alpha", "rating": "useful", "t": 2}),
            json.dumps({"kind": "FIT", "run": "r1", "skill": "alpha", "verdict": "works", "why": "w", "t": 3}),
            json.dumps({"kind": "TRY", "run": "r1", "skill": "alpha", "cmd": ["x"], "exit": 0, "t": 4}),
            json.dumps({"kind": "RATE", "run": "r1", "skill": "beta", "rating": "wrong", "t": 5}),
            json.dumps({"kind": "READ", "run": "r2", "skill": "beta", "sha": "x", "t": 6}),
            json.dumps({"kind": "SCORE", "run": "r2", "chosen": ["beta", "delta", "ghost"], "t": 7}),
            json.dumps({"kind": "FIT", "run": "r2", "skill": "delta", "verdict": "misfit", "why": "w", "t": 8}),
            json.dumps({"kind": "TRY", "run": "r2", "skill": "delta", "cmd": ["x"], "exit": 1, "t": 9}),
            json.dumps({"kind": "READ", "run": "r3", "skill": "ghost", "sha": "x", "t": 10}),
            json.dumps({"kind": "READ", "run": "r3", "skill": "gamma", "sha": "x", "t": 11}),
            "not json", ""]), encoding="utf-8")
        idx = T / "INDEX.md"
        idx.write_text("# Skills index\n\n## Views (lenses on eng) (3)\n\n- **alpha** [T] - a\n- **beta** [T] - b\n- **delta** [D] - d\n\n## Other (1)\n\n- **gamma** [T] - g\n",
                       encoding="utf-8")
        ev, n = ledger_evidence(led)
        ok["suggest counts the evidence kinds"] = (n == 11 and ev["alpha"] == {"useful": 1, "works": 1, "read": 1, "try": 1, "chosen": 0}
                                                   and ev["beta"] == {"useful": 0, "works": 0, "read": 1, "try": 0, "chosen": 1}
                                                   and ev["delta"]["works"] == 0 and ev["delta"]["try"] == 1)
        fam, eng = family_map(idx)
        ok["suggest reads the index families"] = fam == {"alpha": "Views (lenses on eng)", "beta": "Views (lenses on eng)", "delta": "Views (lenses on eng)", "gamma": "Other"} and eng == {"Views (lenses on eng)": "eng"}
        lines.clear()
        rows = suggest(led, src, {"_about": "x", "good": {"skills": ["alpha"]}}, idx, {"beta"}, top=10, min_score=1, log=lines.append)
        ok["suggest ranks by evidence, drops tiers, exclusions and missing"] = (
            [r["skill"] for r in rows] == ["gamma", "delta"] and rows[0]["score"] == 1
            and any("dropped (already in a tier): alpha" in l for l in lines)
            and any("dropped (in an excluded plugin): beta" in l for l in lines)
            and any("dropped (not under --src): ghost" in l for l in lines))
        lines.clear()
        rows = suggest(led, src, {"_about": "x"}, idx, set(), top=10, min_score=1, log=lines.append)
        ok["suggest orders alpha first and names the family engine"] = (
            [r["skill"] for r in rows] == ["alpha", "beta", "gamma", "delta"] and rows[0]["score"] == 7
            and any(l.startswith("  Views (lenses on eng): 3 (needs eng): alpha, beta, delta") for l in lines)
            and not any("Other:" in l for l in lines) and any("Nothing written" in l for l in lines))
        lines.clear()
        rows = suggest(T / "absent.jsonl", src, {}, None, set(), top=10, min_score=1, log=lines.append)
        ok["suggest with no ledger prints an empty tier"] = rows == [] and any("(0 rows)" in l for l in lines)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"pack_build selftest: {sum(ok.values())}/{len(ok)} " + ("PASS" if all(ok.values()) else "FAIL"))
    return all(ok.values())


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tier")
    ap.add_argument("--out")
    ap.add_argument("--src", default=str(Path.home() / ".claude" / "skills"))
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--owner", default=os.environ.get("MAESTRO_SCRUB_OWNER") or Path.home().name)
    ap.add_argument("--workspace", default=os.environ.get("MAESTRO_SCRUB_ROOTS", "C:/Autotrade").split(";")[0])
    ap.add_argument("--tiers", default=str(TIERS))
    ap.add_argument("--version", default="0.1.0")
    ap.add_argument("--publisher", default=None, help="GitHub handle for the README's install line (default: the tier's \"publisher\", else <owner>)")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--suggest", action="store_true", help="print a candidate tier from the Maestro ledger; writes nothing")
    ap.add_argument("--ledger", default=str(LEDGER), help="the Maestro ledger --suggest reads")
    ap.add_argument("--index", default=None, help="skills-index INDEX.md for the family grouping (default: <src>/skills-index/INDEX.md)")
    ap.add_argument("--exclude-plugin", action="append", default=[], help="a plugin.json whose skills --suggest leaves out (repeatable)")
    ap.add_argument("--top", type=int, default=30, help="--suggest: candidates to list (default 30)")
    ap.add_argument("--min-score", type=int, default=1, help="--suggest: least evidence score to be a candidate (default 1)")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if a.suggest:
        exclude: set[str] = set()
        for pj in a.exclude_plugin:
            try:
                for s in json.loads(Path(pj).read_text(encoding="utf-8")).get("skills", []):
                    exclude.add(Path(str(s)).name)
            except Exception as e:
                print(f"pack_build: cannot read --exclude-plugin {pj}: {e}")
                return 2
        src = Path(a.src)
        index = Path(a.index) if a.index else src / "skills-index" / "INDEX.md"
        try:
            tiers = load_tiers(Path(a.tiers))
        except Exception as e:
            print(f"pack_build: cannot read tiers {a.tiers}: {e}")
            return 2
        suggest(Path(a.ledger), src, tiers, index if index.is_file() else None, exclude, max(1, a.top), a.min_score)
        return 0
    if not a.tier or not a.out:
        ap.print_usage()
        print("pack_build: --tier NAME and --out DIR are required (or --selftest)")
        return 2
    return build(a.tier, Path(a.out), Path(a.src), a.write, Path.home(), a.workspace or None, a.owner or None,
                 Path(a.tiers), a.version, publisher=a.publisher)


if __name__ == "__main__":
    sys.exit(main())

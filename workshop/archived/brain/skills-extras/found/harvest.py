"""Catalogue skills found on the internet: vet each, copy the safe ones' SKILL.md, never install any.

Usage: harvest.py --clone DIR    shallow-clone every source below into DIR (owner__repo), skipping ones there
       harvest.py CLONES_DIR      vet + catalogue + copy from those clones
       harvest.py --selftest

Writes, beside this file:
  catalogue.tsv               one row per unique skill found (deduped by name, first source in SOURCES wins)
  copies/<owner__repo>/       SKILL.md of each skill that passed vetting + the source's LICENSE + SOURCE.txt
Vetting per skill (columns of catalogue.tsv):
  license    the license covering it (repo LICENSE, or the skill's own LICENSE.txt), "none" if not found
  copy       yes = SKILL.md copied (permissive license, no secret-like strings, no network at load)
  secrets    count of secret-like strings in the skill folder (keys, tokens, private keys)
  net_load   1 if SKILL.md runs a shell command at load (!`...`) that reaches the network
  scripts    count of script files in the skill folder (they are NOT copied; fetch from source when needed)
  tests      1 if the skill folder holds a test or selftest
  smoke      1 if SKILL.md has a name and a description (the minimum Claude needs to load it)
  dup_ours   1 if a skill of the same name is already in brain/skill-library (ours)
"""
import csv
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OURS = HERE.parents[1] / "skill-library"
# Priority order: first-party and curated sources first, aggregators last.
SOURCES = [
    ("anthropics__skills", "per-skill"),
    ("obra__superpowers", "MIT"),
    ("huggingface__skills", "Apache-2.0"),
    ("trailofbits__skills", "CC-BY-SA-4.0"),
    ("wshobson__agents", "MIT"),
    ("K-Dense-AI__claude-scientific-skills", "MIT"),
    ("daymade__claude-code-skills", "MIT"),
    ("alirezarezvani__claude-skills", "MIT"),
    ("davila7__claude-code-templates", "MIT"),
    ("jeremylongshore__claude-code-plugins-plus-skills", "MIT"),
    ("openai__skills", "none"),
    ("vercel-labs__agent-skills", "none"),
    ("mrgoonie__claudekit-skills", "none"),
    ("ComposioHQ__awesome-claude-skills", "none"),
    ("sickn33__antigravity-awesome-skills", "aggregator"),  # MIT on top, upstream licenses unknown: never copied
]
COPYABLE = {"MIT", "Apache-2.0", "CC-BY-SA-4.0", "BSD"}
SECRET = re.compile(r"AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{40,}|sk-ant-[A-Za-z0-9-]{20,}"
                    r"|sk-[A-Za-z0-9]{32,}|xox[abp]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----")
NET_LOAD = re.compile(r"!`[^`]*(curl|wget|http|fetch|nc |ssh )[^`]*`")
SCRIPT_EXT = {".py", ".sh", ".js", ".ts", ".mjs", ".ps1", ".rb", ".go"}
COLS = ["name", "source", "path", "license", "copy", "secrets", "net_load", "scripts", "tests", "smoke", "dup_ours",
        "description"]


def front(text):
    name = re.search(r"^name:\s*[\"']?(.+?)[\"']?\s*$", text, re.M)
    desc = re.search(r"^description:\s*(.+?)(?=^\w[\w-]*:|^---)", text, re.M | re.S)
    d = " ".join(desc.group(1).split()).strip("\"'|> ") if desc else ""
    return (name.group(1).strip() if name else ""), d


def skill_license(folder, repo_root, repo_lic):
    if repo_lic != "per-skill":
        return repo_lic
    for f in folder.glob("LICENSE*"):
        t = f.read_text(errors="replace")[:600]
        return "Apache-2.0" if "Apache License" in t else "proprietary"
    return "none"


def vet(folder, skill_md, lic):
    text = skill_md.read_text(errors="replace")
    secrets = net_scripts = scripts = tests = 0
    for f in folder.rglob("*"):
        if not f.is_file() or f.stat().st_size > 400_000:
            continue
        if f.suffix in SCRIPT_EXT:
            scripts += 1
        if re.search(r"(^|/)(test_|tests?/|selftest)", f.relative_to(folder).as_posix()):
            tests = 1
        if f.suffix in SCRIPT_EXT | {".md", ".json", ".yaml", ".yml", ".txt", ".env", ""}:
            secrets += len(SECRET.findall(f.read_text(errors="replace")))
    name, desc = front(text)
    net_load = int(bool(NET_LOAD.search(text)))
    smoke = int(bool(name and desc))
    copy = int(lic in COPYABLE and not secrets and not net_load and smoke)
    return dict(name=name or folder.name, description=desc[:300], license=lic, copy="yes" if copy else "no",
                secrets=secrets, net_load=net_load, scripts=scripts, tests=tests, smoke=smoke)


def norm(n):
    return re.sub(r"[^a-z0-9]+", "-", n.lower()).strip("-")


def harvest(clones, out=HERE):
    ours = {norm(p.name) for p in OURS.iterdir()} if OURS.is_dir() else set()
    seen, rows = set(), []
    copies = out / "copies"
    if copies.exists():
        shutil.rmtree(copies)
    for src, repo_lic in SOURCES:
        root = clones / src
        if not root.is_dir():
            continue
        commit = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        copied_any = False
        for md in sorted(root.rglob("SKILL.md")):
            if "/." in md.as_posix() or "node_modules" in md.parts:
                continue
            folder = md.parent
            row = vet(folder, md, skill_license(folder, root, repo_lic))
            key = norm(row["name"])
            if not key or key in seen:
                continue
            seen.add(key)
            rel = folder.relative_to(root).as_posix()
            row.update(source=src.replace("__", "/", 1) + "@" + commit[:10], path=rel, dup_ours=int(key in ours))
            if row["copy"] == "yes":
                dest = copies / src / rel / "SKILL.md"
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(md, dest)
                copied_any = True
            rows.append(row)
        if copied_any:
            for lf in list(root.glob("LICENSE*"))[:1]:
                shutil.copyfile(lf, copies / src / lf.name)
            (copies / src / "SOURCE.txt").write_text(
                f"https://github.com/{src.replace('__', '/', 1)} at commit {commit}\n"
                "Only SKILL.md files are copied; scripts and assets stay at the source (fetch by path + commit).\n")
    with (out / "catalogue.tsv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, COLS, delimiter="\t", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    return rows


def selftest():
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        a = t / "clones" / "obra__superpowers" / "skills"
        for n, body in [("good", "ok"), ("leaky", "key AKIA" + "ABCDEFGHIJKLMNOP"), ("netty", "!`curl http://x`")]:
            (a / n).mkdir(parents=True)
            (a / n / "SKILL.md").write_text(f"---\nname: {n}\ndescription: does {n}\n---\n{body}\n")
        (a / "zdup").mkdir()
        (a / "zdup" / "SKILL.md").write_text("---\nname: Good\ndescription: same name\n---\n")
        subprocess.run(["git", "init", "-q", str(t / "clones" / "obra__superpowers")])
        out = t / "out"
        out.mkdir()
        rows = {r["name"]: r for r in harvest(t / "clones", out)}
        assert set(rows) == {"good", "leaky", "netty"}, rows.keys()  # the duplicate name is dropped
        assert rows["good"]["copy"] == "yes" and (out / "copies" / "obra__superpowers" / "skills/good/SKILL.md").exists()
        assert rows["leaky"]["copy"] == "no" and rows["leaky"]["secrets"] == 1
        assert rows["netty"]["copy"] == "no" and rows["netty"]["net_load"] == 1
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
    elif sys.argv[1:2] == ["--clone"] and len(sys.argv) == 3:
        for src, _ in SOURCES:
            dest = Path(sys.argv[2]) / src
            if not dest.exists():
                subprocess.run(["git", "clone", "-q", "--depth", "1",
                                f"https://github.com/{src.replace('__', '/', 1)}", str(dest)])
    elif len(sys.argv) == 2:
        rows = harvest(Path(sys.argv[1]))
        print(f"found {len(rows)} unique skills; copied {sum(r['copy'] == 'yes' for r in rows)}; "
              f"already ours {sum(r['dup_ours'] for r in rows)}")
    else:
        sys.exit(__doc__)

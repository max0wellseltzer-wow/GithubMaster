"""resurrection's engine: a file is buried, and only its written description may bring it back. What does not rise was never
written down.

    bury     --set module=<file> --set test="<command>": in {dir}/grave/ (a copy of the repo) the tests are green with the
             module and red without it, and red with an empty file in its place; then it is gone from the grave
    will     gate: WILL.md, the description. It may name anything the outside sees (names, arguments, messages, file
             formats), never the code: no line of the module of 30 characters or more, and at most `share` percent of its length
    rise     the rebuilt file, written to {dir}/rebuilt/ by someone who read WILL.md and nothing else, takes the module's place
             in a fresh copy of the repo and its tests are run: `risen`, or `gaps` with the first things the will forgot, for
             the next round. A rebuilt file that is the old one, whole or nearly, is a copy, and so is one that goes and
             reads it. --set keep=<path>: the proved WILL.md is put there too
"""

from __future__ import annotations

import ast
import difflib
import re
import shutil
import textwrap
from pathlib import Path

from workkit import Bench, Job, broken, copy_of, done, main, sh, tail


def bury(job: Job) -> None:
    module, test = job.var("module"), job.var("test")
    if not (job.repo / module).is_file():
        broken(f"no {module} here")
    grave = job.dir / "grave"
    shutil.rmtree(grave, ignore_errors=True)
    with copy_of(job.repo) as top:
        shutil.copytree(top, grave)
    code, said, _ = sh(test, grave)
    if code:
        done("refused", tail(said), "the tests are red before anything is buried")
    (grave / module).unlink()
    if sh(test, grave)[0] == 0:
        done("refused", f"the tests pass without {module}: they would not notice who came back")
    (grave / module).write_text("", encoding="utf-8")          # tests kept inside the module go with it: an empty file would pass its own
    hollow = sh(test, grave)[0] == 0
    (grave / module).unlink()
    if hollow:
        done("refused", f"the tests pass with an empty file in the place of {module}: they are inside it, and a rebuild would grade itself. "
             f"Put a test in a file beside it (say test_{Path(module).name}) and start again with --set test=\"<the command that runs that file>\"")
    job.freeze([module])
    done("done", f"{module} is buried ({len((job.repo / module).read_text(encoding='utf-8'))} characters); its tests know it is gone")


def will(job: Job) -> None:
    module = job.var("module")
    source, text = (job.repo / module).read_text(encoding="utf-8"), job.text("WILL.md")
    flat = re.sub(r"\s+", "", text)
    copied = [x.strip() for x in source.splitlines() if len(x.strip()) >= 30 and re.sub(r"\s+", "", x) in flat]
    prose = documented(source)
    copied = [x for x in copied if x not in prose]
    # a message or a help text is what the outside sees; a line that is code is not
    copied = [x for x in copied if re.search(r"[=(]\S*|\breturn\b|\bfor\b.*\bin\b", x) and not x.startswith(("#", '"', "'"))]
    most = len(source) * job.var("share", 60) // 100
    bad = [f"code, not a description: {x[:100]}" for x in copied[:8]]
    bad += [f"a block of {len(b.splitlines())} lines that runs as Python is the module, not its description: {b.splitlines()[0][:80]}" for b in re.findall(r"```\w*\n(.*?)```", text, re.S)
            if len(b.splitlines()) > 4 and re.search(r"^\s*(def|for|if|while|return)\b", b, re.M) and parses(b)]
    bad += [f"{len(text)} characters, {most} at most: a will as long as the life is a copy"] * (len(text) > most)
    bad += ["it is almost empty"] * (len(text.split()) < 30)
    done("refused" if bad else "done", *bad, f"{len(text)} characters for {len(source)} of code")


def parses(text: str):
    try:
        return ast.parse(textwrap.dedent(text))
    except SyntaxError:
        return None


def documented(source: str) -> set[str]:
    """The lines of a Python file's docstrings: words already, so a will may use them."""
    tree = parses(source)
    return {x.strip() for n in (ast.walk(tree) if tree else []) if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) for x in (ast.get_docstring(n, clean=False) or "").splitlines()}


def bones(text: str) -> str:
    """Python code with its names, words and spaces taken out: what is left when a copy is dressed up."""
    tree = parses(text)
    if not tree:
        return re.sub(r"\s+", "", text)
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and ast.get_docstring(n):
            n.body = n.body[1:]
    return re.sub(r"(id|arg|name|attr)='[^']*'|kwd_attrs=\[[^]]*\]", "", ast.dump(tree))


def same_life(old: str, new: str) -> str:
    """Why this is the old file come back in disguise, or ""."""
    a, b = ([x.strip() for x in t.splitlines() if len(x.strip()) >= 12 and x.strip() not in documented(t)] for t in (old, new))
    alike = difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() if len(a) >= 8 else float(a == b)
    if alike >= 0.8:
        return f"{alike:.0%} of its lines are the old file's, word for word"
    if bones(old) == bones(new) and len(bones(old)) > 500:
        return "it is the old file, names and spaces aside"
    calls = lambda t: {getattr(n.func, "id", getattr(n.func, "attr", "")) for n in ast.walk(parses(t) or ast.Module([], [])) if isinstance(n, ast.Call)}  # noqa: E731
    reach = sorted((calls(new) - calls(old)) & {"exec", "eval", "compile", "__import__", "run", "Popen", "check_output", "system", "spec_from_file_location", "import_module"})
    return f"it calls {', '.join(reach)}, which the old file never did: what it fetches is not written in it" if reach else ""


def rise(job: Job) -> None:
    module, test = job.var("module"), job.var("test")
    body = job.dir / "rebuilt" / Path(module).name
    if not body.is_file():
        broken(f"no rebuilt/{body.name}: the builder writes it from WILL.md alone")
    copy = same_life(*(p.read_text(encoding="utf-8", errors="replace") for p in (job.repo / module, body)))
    if copy:
        done("gaps", f"a copy, not a resurrection: {copy}")
    with copy_of(job.repo) as top:                 # not the grave: its tests lay open to the builder all along
        shutil.copy2(body, top / module)
        code, said, secs = sh(test, top, timeout=300)
    wrong = [x for x in said.splitlines() if re.search(r"\bFAIL|Error|wanted|expected|not ok|^\s{2}\S", x)][:12]
    if code:
        job.save(f"GAPS-{job.vars.get('round', 1)}.md", said[-6000:] + "\n")
        done("gaps", *wrong, f"it did not rise: {tail(said, 1)[:200]}. What the tests ask and WILL.md does not say goes in WILL.md")
    shutil.rmtree(job.dir / "grave", ignore_errors=True)
    kept = job.vars.get("keep", "")
    if kept:
        (job.repo / kept).parent.mkdir(parents=True, exist_ok=True)
        (job.repo / kept).write_text(job.text("WILL.md"), encoding="utf-8", newline="\n")
    job.hand("true-tests", f"the tests of {module} catch what a rebuild of it can get wrong: feed odd inputs to it and to {body.as_posix()}, and test each answer that differs", "the rebuild passes every test; what differs from the old file is what no test sees",
             target=module, test=test)
    done("risen", f"the description is {'in ' + kept if kept else 'only in the run folder (--set keep=<path> puts it in the repo)'}",
         f"a module written from the description ({len(body.read_text(encoding='utf-8'))} characters) passes every test in {secs:.1f} s; whether its builder was a stranger, the step's note says")


def selftest() -> int:
    code = "def slug(title, most=20):\n    kept = ''.join(c if c.isalnum() else '-' for c in title.lower())\n    return '-'.join(p for p in kept.split('-') if p)[:most]\n"
    test = "import mod\nassert mod.slug('A  B!') == 'a-b', 'spaces'\nassert mod.slug('x' * 30) == 'x' * 20, 'wanted 20 characters'\nprint('ok')\n"
    b = Bench("resurrection", {"mod.py": code, "test_mod.py": test}, {"module": "mod.py", "test": "python test_mod.py", "share": "300"})
    b.expect("a tested module", bury, "done", "buried")
    b.check("it is still in the grave", not (b.job.dir / "grave" / "mod.py").exists() and (b.job.dir / "grave" / "test_mod.py").exists())
    b.job.save("WILL.md", "The module does this: " + code + " and that is all there is to say about it, " * 5)
    b.expect("a will that is the code", will, "refused", "code, not a description")
    words = "`slug(title, most)` turns a title into lower case; every run of characters that are not letters or digits becomes one dash, with none at either end. "
    b.job.save("WILL.md", words * 2)
    b.expect("a will in words", will, "done")
    b.expect("nothing rebuilt yet", rise, "", "WILL.md alone")
    mine = "import re\ndef slug(title, most=99):\n    return re.sub('[^a-z0-9]+', '-', title.lower()).strip('-')[:most]\n"
    b.job.save("rebuilt/mod.py", mine)
    b.expect("the will forgot the limit", rise, "gaps", "wanted 20 characters")
    b.job.save("rebuilt/mod.py", mine.replace("99", "20"))
    b.expect("it rises", rise, "risen", "passes every test")
    b.job.save("rebuilt/mod.py", code)
    b.expect("the old file handed back", rise, "gaps", "a copy, not")
    b.job.save("rebuilt/mod.py", code.replace("kept", "clean").replace("title", "text") + "\n")
    b.expect("the old file with other names", rise, "gaps", "names and spaces aside")
    b.job.save("rebuilt/mod.py", code + "UNUSED = 1\n")
    b.expect("the old file and one line more", rise, "gaps", "a copy")
    b.job.save("rebuilt/mod.py", "exec(open('../../mod.py').read())\n")
    b.expect("a file that goes and reads the old one", rise, "gaps", "it calls exec")
    b.job.save("rebuilt/mod.py", "x = 1\n")
    b.job.save("grave/test_mod.py", "print(1)\n")
    b.expect("nothing rebuilt, and the tests in the grave gutted", rise, "gaps", "did not rise")
    b.job.save("WILL.md", words * 2 + "```python\ndef slug(t, m=20):\n    k = []\n    for c in t:\n        k.append(c)\n    return k\n```\n")
    b.expect("a will with a program in it", will, "refused", "runs as Python")
    b.write({"test_mod.py": "print('ok')\n"})
    b.expect("tests that never look", bury, "refused", "would not notice")
    b.write({"mod.py": code + "assert slug('A  B!') == 'a-b'\n"})
    b.job.vars["test"] = "python mod.py"
    b.expect("tests that live in the module", bury, "refused", "grade itself")
    return b.end()


if __name__ == "__main__":
    main({"bury": bury, "will": will, "rise": rise}, selftest)

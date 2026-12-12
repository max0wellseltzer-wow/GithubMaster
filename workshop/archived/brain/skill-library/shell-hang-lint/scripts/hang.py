"""Lint shell text for hangs. Usage: hang.py FILE|- | hang.py selftest"""
import re, sys
RULES = [("cat with no file waits on stdin", r"(^|[;&|]\s*)cat\s*(>[^;&|\n]*)?\s*(;|&&|$)"),
         ("heredoc and a stdin redirect fight; the last one wins", r"<<-?\s*['\"]?\w+['\"]?[^\n]*\s<\s*\S"),
         ("python - with no heredoc or pipe opens a prompt", r"(^|[;&]\s*)python[\w.]*(\s+-\w+)*\s+-\s*(;|&&|$)"),
         ("bare check.bat: call ./check.bat here", r"(^|[;&|]\s*)check(_all)?\.bat"),
         ("git add -A at the root is not allowed here", r"git add (-A|--all|\.)(\s|$)"),
         ("read waits on input", r"(^|[;&|]\s*)read\s+\w")]
def lint(t):
    return [m for m, p in RULES if re.search(p, t, re.M)]
a = sys.argv[1:]
if a == ["selftest"]:
    assert lint("cd x; cat > /dev/null; python y")[0].startswith("cat")
    assert any("heredoc" in x for x in lint("python -I - <<'E' < /dev/null\n"))
    assert any("bare" in x for x in lint("cd a && check.bat"))
    assert lint("cat file.txt; ./check.bat; python x.py") == []
    print("selftest passed")
else:
    t = sys.stdin.read() if a[0] == "-" else open(a[0], encoding="utf8").read()
    r = lint(t)
    print("\n".join(r) if r else "clean")

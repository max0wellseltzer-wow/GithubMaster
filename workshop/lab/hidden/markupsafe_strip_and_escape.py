"""Hidden test for the contest in trials/contest.txt: run from the contest's copy of pallets/markupsafe, after the session.

    PYTHONPATH=src python <GithubMaster>/workshop/lab/hidden/markupsafe_strip_and_escape.py

It lives outside the copy, so the session that did the task could not read it. Prints PASSED or fails on the first
case that does not hold.
"""
import subprocess
import sys

from markupsafe import Markup, strip_and_escape

cases = [("<b>a &amp; b</b>", "a &amp; b"), ("x < y", "x &lt; y"), ("<p>one</p>\n<p>two</p>", "one two"),
         ("", ""), (Markup("<i>it&#39;s</i>"), "it&#39;s")]
for given, want in cases:
    got = strip_and_escape(given)
    assert isinstance(got, Markup), f"strip_and_escape({given!r}) is {type(got).__name__}, not Markup"
    assert got == Markup(want), f"strip_and_escape({given!r}) == {got!r}, want {want!r}"
tests = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"],
                       capture_output=True, text=True)
assert tests.returncode == 0, "its own tests fail now:\n" + tests.stdout[-600:]
print("PASSED")

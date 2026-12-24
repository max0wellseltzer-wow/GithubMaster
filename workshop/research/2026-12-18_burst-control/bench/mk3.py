"""Task 2 (modify an existing file): mk3.py DIR makes a repo with tally.py, test_tally.py (one failing test for the
new feature), spec3.md. hidden3.py DIR scores 14 hidden checks."""
import sys, subprocess
from pathlib import Path
d = Path(sys.argv[1]); d.mkdir(parents=True, exist_ok=True)
(d / "tally.py").write_text('''def tally(text):
    """Word counts: lowercase, split on whitespace."""
    out = {}
    for w in text.lower().split():
        out[w] = out.get(w, 0) + 1
    return out
''')
(d / "test_tally.py").write_text('''from tally import tally, top
assert tally("a b a") == {"a": 2, "b": 1}
assert tally("Hi, hi!") == {"hi": 2}
assert top("b a b c", 2) == [("b", 2), ("a", 1)]
print("ok")
''')
(d / "spec3.md").write_text('''Change tally.py (keep it a plain module, no new files).
1. tally ignores punctuation at the START and END of a word (hi, "hi" and hi! are one word; don't-stop keeps its inner
   punctuation); a token of only punctuation is not a word.
2. Add top(text, n): the n most frequent words as [(word, count)], highest count first, ties by word A-Z; n<=0 -> [];
   n larger than the word count returns all.
3. tally("") == {}.
''')
subprocess.run("git init -q && git add . && git commit -qm s", shell=True, cwd=d)

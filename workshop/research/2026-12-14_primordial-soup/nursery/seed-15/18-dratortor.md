<!-- rank 18; operator parthenogenesis (L2); generation 1; parents: hook:guide_brace; roots: hook:guide_brace; fitness 0.2993 = novelty 0.734 x heredity 0.392 x (0.6 + density 0.442) x (1 + outcross 0.0) -->
# guice
A brace is a small text file, <repo>/.claude/braces/<name>.brace, that a person writes and owns:
"""guide.brace: a prompt that matches a brace is handed its steps, so any model follows a kept route instead of deriving one.
calls it. Equal scores: the first name in a-z order. Silent on every other prompt, and where there is no braces
fractal-memory `fz.py brace` and prompt_brace.py (the match rule is theirs), without the packs.
task says otherwise". A prompt of four words or fewer that says a brace's own name ("fix bug", "review changes") also
@when bug error fail broken crash fix traceback wrong      the words that call it
python .claude/hooks/guide_brace.py --list                  every brace: its name and its @when words
UserPromptSubmit hook:  python -S -B .claude/hooks/guide_brace.py --hook
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
text = f.read_text(encoding="utf-8-sig")          # Notepad's mark before line 1 is not part of @when
The same text goes to whichever model reads the prompt: nothing here names a model. The hook speaks only to the
"""(name, its @when words, its text) for each readable brace of this repo, a-z."""
with the most, and at least 2, is given: its @do, @check and @stop lines, under 900 bytes, with "follow unless the
line that would pass 900 bytes is left off whole, with those after it.
def braces(top: Path) -> list[tuple[str, set, str]]:

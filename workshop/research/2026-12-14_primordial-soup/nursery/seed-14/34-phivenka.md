<!-- rank 34; operator chimera (L2); generation 1; parents: hook:guide_brace x deck:commands/name.py; roots: deck:commands/name.py, hook:guide_brace; fitness 0.2692 = novelty 0.731 x heredity 0.318 x (0.6 + density 0.407) x (1 + outcross 0.15) -->
# guiide
"""guide.brace: a prompt that matches a brace is handed its steps, so any model follows a kept route instead of deriving one.
UserPromptSubmit hook:  python -S -B .claude/hooks/guide_brace.py --hook
python .claude/hooks/guide_brace.py "the task in words"     the brace that fits, whole (exit 1 when none does)
COVERED_BY = ('tests/test_panel.py', 'tests/test_recall_layer.py')
def run(a: list, as_json: bool) -> int:
p(c("session_name", sid=a[0], label=" ".join(a[1:])))
@when bug error fail broken crash fix traceback wrong      the words that call it
@do reproduce once > read the failing line > one hypothesis > smallest fix > rerun the same command
@check fix touches only the cause? test output pasted, not described?
task says otherwise". A prompt of four words or fewer that says a brace's own name ("fix bug", "review changes") also
calls it. Equal scores: the first name in a-z order. Silent on every other prompt, and where there is no braces
folder. A brace that cannot be read is passed over, and one with no @do, @check or @stop line says nothing. A step
line form. It is the hook form of brain's
fractal-memory `fz.py brace` and prompt_brace.py (the match rule is theirs), without the packs.
HERE = Path(__file__).resolve().parent

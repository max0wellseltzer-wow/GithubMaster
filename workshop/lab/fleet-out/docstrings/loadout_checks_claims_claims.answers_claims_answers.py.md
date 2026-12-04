# claims_answers.py: docstring audit

**Result:** 3 of the 5 functions have no docstring: `unanswered`, `reply` and `selftest`. The 2 that do (`human`, `turn`) still match the code. The file has no classes or methods.

| Function | Line | Status |
|---|---|---|
| `human` | `claims_answers.py:32-44` | Has one, matches. Returns the queued-command prompt when the origin kind is `human` (`:35-36`). Otherwise returns typed user text, skipping meta lines and text that starts with `<` (`:38-44`), or `''`. |
| `turn` | `claims_answers.py:47-66` | Has one, matches. Returns `(asked, "\n".join(said))` (`:66`). A typed prompt resets both (`:59-60`). Before the first typed prompt, nothing is collected (`started`, `:61,64`). |
| `unanswered` | `claims_answers.py:69-75` | **No docstring** |
| `reply` | `claims_answers.py:78-89` | **No docstring** |
| `selftest` | `claims_answers.py:92-117` | **No docstring** |

## Proposed diff

```diff
--- a/loadout/checks/claims/claims.answers/claims_answers.py
+++ b/loadout/checks/claims/claims.answers/claims_answers.py
@@ -69,6 +69,13 @@
 def unanswered(asked: list, said: str) -> list:
+    """The owner's questions this turn that `said` did not touch, in order, each listed once.
+
+    A question is a run of text ending in "?" with no ".", "!", "?" or newline before it. Its subject is
+    its words of 4+ letters that are not in COMMON. It counts as unanswered when `said` is blank, or when
+    it has a subject and no subject word's first 5 letters appear in `said` (case-insensitive).
+    """
     low, out = said.lower(), []
     for question in dict.fromkeys(q.strip() for words in asked for q in QUESTION.findall(words)):
         subject = [w for w in re.findall(r"[a-z]{4,}", question.lower()) if w not in COMMON]
@@ -78,6 +85,12 @@
 def reply(ev: dict) -> dict | None:
+    """Stop-hook handler: a kit.block naming up to 4 unanswered questions (each cut to 120 chars), or None.
+
+    Returns None when the event has stop_hook_active, when transcript_path cannot be opened (OSError),
+    or when every question this turn was touched.
+    """
     if ev.get("stop_hook_active"):
         return None
     try:
@@ -92,6 +105,12 @@
 def selftest() -> int:
+    """Run reply() on made-up transcripts in a kit.sandbox() dir; return kit.report's exit code.
+
+    Covers: answered, missed and answered questions sent mid-turn (queued_command), greetings with and
+    without text, an earlier turn being ignored, no question at all, never blocking twice in a row, the
+    question being quoted in the block message, and an event with no transcript.
+    """
     top, bad = kit.sandbox(), []
     user = lambda t: json.dumps({"type": "user", "message": {"role": "user", "content": t}})  # noqa: E731
     queued = lambda t: json.dumps({"type": "attachment", "attachment": {"type": "queued_command", "prompt": t,  # noqa
```

## Note: one claim in the module docstring may be too broad
`claims_answers.py:12` says the hook is silent when "the transcript cannot be read". But `reply` only catches `OSError` (`:83`). Reading with `read_text(encoding="utf-8")` (`:82`) raises `UnicodeDecodeError` on a file that is not valid UTF-8, and that is a `ValueError`, not an `OSError`. So a non-UTF-8 transcript would not be handled here. Whether `kit.run` catches the error higher up is NOT CHECKED, because I did not read `hookkit`. Either widen the `except` to `(OSError, ValueError)`, or narrow the docstring to "cannot be opened". This isn't in the diff because it means changing either the code or the text.

The behaviour of `kit.block`, `kit.sandbox`, `kit.report` and `kit.run` is NOT CHECKED. The docstrings above describe only what this file passes to them.

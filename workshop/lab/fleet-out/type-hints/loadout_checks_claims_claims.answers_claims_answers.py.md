I added the missing hints in `claims_answers.py`. Every function already had a signature, so what was missing was the element types inside the bare `list` and `tuple` hints, and types for the empty lists created inside functions. Where an empty list was set up together with other names on one line, I split that line so each list can carry a type. The values assigned are the same, so behaviour does not change. Nothing was run, so the change is untested.

```diff
--- a/loadout/checks/claims/claims.answers/claims_answers.py
+++ b/loadout/checks/claims/claims.answers/claims_answers.py
@@ -44,9 +44,11 @@
     return "" if text.startswith("<") else text
 
 
-def turn(lines: list) -> tuple:
+def turn(lines: list[str]) -> tuple[list[str], str]:
     """(the owner's words this turn, the session's text this turn)."""
-    asked, said, started = [], [], False
+    asked: list[str] = []
+    said: list[str] = []
+    started = False
     for line in lines:
         try:
             entry = json.loads(line)
@@ -66,8 +68,9 @@
     return asked, "\n".join(said)
 
 
-def unanswered(asked: list, said: str) -> list:
-    low, out = said.lower(), []
+def unanswered(asked: list[str], said: str) -> list[str]:
+    low = said.lower()
+    out: list[str] = []
     for question in dict.fromkeys(q.strip() for words in asked for q in QUESTION.findall(words)):
         subject = [w for w in re.findall(r"[a-z]{4,}", question.lower()) if w not in COMMON]
         if not low.strip() or (subject and not any(w[:5] in low for w in subject)):
@@ -90,5 +93,6 @@
 
 
 def selftest() -> int:
-    top, bad = kit.sandbox(), []
+    top: Path = kit.sandbox()
+    bad: list[str] = []
     user = lambda t: json.dumps({"type": "user", "message": {"role": "user", "content": t}})  # noqa: E731
```

**Where each type comes from**
- **`turn(lines: list[str])`**: the file's only call passes `read_text(...).splitlines()`, which is a list of strings (claims_answers.py:82, 85).
- **`asked: list[str]`**: it holds the results of `human()`, which returns `str` (claims_answers.py:32, 57, 60, 62).
- **`said: list[str]`**: it gets `str(...)` values added to it (claims_answers.py:65).
- **`-> tuple[list[str], str]`**: the function returns `asked, "\n".join(said)` (claims_answers.py:66).
- **`unanswered(asked: list[str], said: str) -> list[str]`**: its input is `*turn(lines)` (claims_answers.py:85), and it returns the question strings it collects (claims_answers.py:74).
- **`top: Path`**: `kit.sandbox()` returns `Path` (loadout/kits/hookkit.py:292).
- **`bad: list[str]`**: only f-strings and string literals are added to it, and it is passed to `kit.report(name: str, bad: list)` (claims_answers.py:112–117; hookkit.py:303).
- **`reply(ev: dict) -> dict | None`**: I left this as it was. It matches `kit.run`'s contract, `reply(ev) -> dict | None` (hookkit.py:6), and `kit.block` returns `dict` (hookkit.py:143).

**Hints I was unsure of or left out**
- **Bare `dict` (in `human(entry: dict)` and `reply(ev: dict) -> dict | None`)**: I left these alone. `dict[str, Any]` would be more precise but needs `from typing import Any`, which adds an import to a hook that runs under `python -S`. `hookkit` also uses bare `dict` everywhere, for example at hookkit.py:40 and 143.
- **The three lambdas (`user`, `queued`, `says`, claims_answers.py:94–98)**: I left these untyped. Typing them as `Callable[[str], str]` would mean importing `Callable` or rewriting them as `def`s.
- **`typed` (claims_answers.py:58)**: not annotated. Its type is `str | bool`, because `words and ...` gives back `""` when there are no words. Annotating it honestly would only make that quirk visible, without adding much.
- **Other callers of `turn` or `unanswered`**: NOT CHECKED. I could only read files, not search the repo, so I don't know whether any other module imports these functions with different argument types. The types above rest on the uses inside this file.
- **Python version**: the `list[str]` hints need Python 3.9 or later at runtime, or the existing `from __future__ import annotations` (claims_answers.py:15), which is present. The file already uses `dict | None` in a signature (claims_answers.py:78), so this adds no new version requirement.

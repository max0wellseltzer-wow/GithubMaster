<!-- rank 9; operator parthenogenesis (L2); generation 1; parents: deck:lace/__init__.py; roots: deck:lace/__init__.py; fitness 0.3423 = novelty 0.739 x heredity 0.445 x (0.6 + density 0.441) x (1 + outcross 0.0) -->
# init
input    (pre-tool)   the call's arguments, rewritten (Claude Code's updatedInput); later braces see the new ones
- fail open: a brace that raises is skipped and its error logged (DECK_HOME/lace/errors.log). Deck never blocks
"""The lace: Deck's plug-in bus for braces. A brace is one small module that takes a piece of work off the model.
(stop)       the model is sent back once with the reason
"gauge", "negcache", "residency", "twins", "drift", "orient", "polltrap", "laws", "speechact", "certs", "doneproof", "planfirst", "reprofirst", "askcover", "redlast", "callers", "subproof", "hedgecheck", "intentions",
"lace": {"NAME": false}; DECK_LACE=0 in the environment turns every brace off at once.
pre_tool  post_tool  post_fail  prompt  stop  session_start  compact  end
the rest wait for Max (DEFAULT_OFF says why). `deck lace on|off NAME` (or `all`) is Max's switch; config
deny     (pre-tool)   refuse the call; the reason is what the model reads instead of a tool result
TOOLS_ONLY = ["census", "uptake", "prophet", "tactics", "drill"]
context  (any)        text added for the model (additionalContext); every brace's text is joined
Every Claude Code hook event Deck sees (pre-tool, post-tool, post-fail, prompt, stop, session-start, compact, end)
- every verdict is counted in DECK_HOME/lace/fired.jsonl (time, brace, event, kind, session), so `deck lace`
asked at all until its file changes or RETRY_S pass, then tried once more (an old sibling repo, a half-done
"subroute", "misroute", "think", "atlas", "preload", "offer", "selfcheck"]

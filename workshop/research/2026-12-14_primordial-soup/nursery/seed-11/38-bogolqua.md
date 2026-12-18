<!-- rank 38; operator parthenogenesis (L2); generation 1; parents: deck:brace/gateway.py; roots: deck:brace/gateway.py; fitness 0.2646 = novelty 0.739 x heredity 0.348 x (0.6 + density 0.428) x (1 + outcross 0.0) -->
# gatewaway
base_url = http://127.0.0.1:8790/v1      api_key = the text of DECK_HOME/gateway_token
3 private   secrets or personal data in it: the local model takes it if there is one (the data never leaves);
"""The gateway: one OpenAI-compatible endpoint on this machine that routes every request, so an app or agent that
Every request is one line in DECK_HOME/lace/router.jsonl (`deck router`).
`deck paid on gateway`; until then a request the local model cannot take is answered with an error that says so.
2 cache     an answer of the same meaning, to the same system prompt, is handed back (deck/brace/semcache.py)
p = store.path("gateway_token")
return "\n".join(str(c.get("text") or "") for c in content if isinstance(c, dict))
model    = "auto" (route it) | "local" | "haiku" | "sonnet" | "opus" (send it there)
otherwise a cloud model gets it masked and the answer is unmasked (lace/egress.py)
already speaks the OpenAI chat API gets semantic routing without changing its code. Point it at
"""The conversation as one prompt for `claude -p`."""
NAMES = ("auto", "local", "haiku", "sonnet", "opus")
For each request, in order, all by code (deck/lace/sense.py and friends), deciding in about a millisecond:
if isinstance(content, str):

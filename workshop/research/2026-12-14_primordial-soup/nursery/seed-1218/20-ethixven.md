<!-- rank 20; operator inversion (L2); generation 1; parents: deck:brace/gateway.py; roots: deck:brace/gateway.py; fitness 0.3101 = novelty 0.597 x heredity 0.498 x (0.6 + density 0.446) x (1 + outcross 0.0) -->
# gaway
"""The gateway: one OpenAI-compatible endpoint on this machine that routes every request, so an app or agent that
already speaks the OpenAI chat API gets semantic routing without changing its code. Point it at
base_url = http://127.0.0.1:8790/v1      api_key = the text of DECK_HOME/gateway_token
model    = "auto" (route it) | "local" | "haiku" | "sonnet" | "opus" (send it there)
For each request, in order, all by code (deck/lace/sense.py and friends), deciding in about a millisecond:
1 screen    the conversation is read for injected instructions (lace/screen.py); a strong hit is refused with
finish_reason "content_filter" before any model sees it
2 cache     an answer of the same meaning, to the same system prompt, is handed back (deck/brace/semcache.py)
3 private   secrets or personal data in it: the local model takes it if there is one (the data never leaves);
5 think     the effort for that call (lace/think.py)
4 rung      difficulty and language pick the model (routine -> local or haiku, standard -> sonnet, hard -> opus)
otherwise a cloud model gets it masked and the answer is unmasked (lace/egress.py)
Cloud calls go through deck cascade's one call path (`claude -p`, your plan, no API key) and only when Max has run
`deck paid on gateway`; until then a request the local model cannot take is answered with an error that says so.
Every request is one line in DECK_HOME/lace/router.jsonl (`deck router`).
deck router serve [--port 8790]
Listens on 127.0.0.1 only and needs the token as a bearer key, so no web page or other machine can reach it.
NAMES = ("auto", "local", "haiku", "sonnet", "opus")
p = store.path("gateway_token")
if not os.path.isfile(p):
with open(p, "w", encoding="utf-8") as f:
f.write(secrets.token_urlsafe(24))
with open(p, encoding="utf-8") as f:
def _text(content) -> str:

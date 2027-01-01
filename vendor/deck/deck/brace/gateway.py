"""The gateway: one OpenAI-compatible endpoint on this machine that routes every request, so an app or agent that
already speaks the OpenAI chat API gets semantic routing without changing its code. Point it at

    base_url = http://127.0.0.1:8790/v1      api_key = the text of DECK_HOME/gateway_token
    model    = "auto" (route it) | "local" | "haiku" | "sonnet" | "opus" (send it there)

For each request, in order, all by code (deck/lace/sense.py and friends), deciding in about a millisecond:
  1 screen    the conversation is read for injected instructions (lace/screen.py); a strong hit is refused with
              finish_reason "content_filter" before any model sees it
  2 cache     an answer of the same meaning, to the same system prompt, is handed back (deck/brace/semcache.py)
  3 private   secrets or personal data in it: the local model takes it if there is one (the data never leaves);
              otherwise a cloud model gets it masked and the answer is unmasked (lace/egress.py)
  4 rung      difficulty and language pick the model (routine -> local or haiku, standard -> sonnet, hard -> opus)
  5 think     the effort for that call (lace/think.py)
Cloud calls go through deck cascade's one call path (`claude -p`, your plan, no API key) and only when Max has run
`deck paid on gateway`; until then a request the local model cannot take is answered with an error that says so.
Every request is one line in DECK_HOME/lace/router.jsonl (`deck router`).

    deck router serve [--port 8790]
Listens on 127.0.0.1 only and needs the token as a bearer key, so no web page or other machine can reach it.
"""
import hashlib
import json
import secrets
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from deck.base import store
from deck.lace import egress, screen, sense, think

PORT = 8790
NAMES = ("auto", "local", "haiku", "sonnet", "opus")


def token() -> str:
    return store.secret("gateway_token", 24)


def _text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):  # [{"type": "text", "text": ...}, ...]
        return "\n".join(str(c.get("text") or "") for c in content if isinstance(c, dict))
    return ""


def flat(messages: list) -> str:
    """The conversation as one prompt for `claude -p`."""
    return "\n\n".join(f"{str(m.get('role') or 'user').upper()}: {_text(m.get('content'))}" for m in messages
                       if isinstance(m, dict))


def plan(messages: list, model: str = "auto") -> dict:
    """{"to": refuse|cache|local|haiku|sonnet|opus, "effort", "mask", "why", "scope", "ask", "answer"?}. Pure code."""
    from deck.brace import local, semcache
    msgs = [m for m in messages if isinstance(m, dict)]
    system = "\n".join(_text(m.get("content")) for m in msgs if m.get("role") == "system")
    users = [_text(m.get("content")) for m in msgs if m.get("role") == "user"]
    ask = users[-1] if users else ""
    read = "\n".join(_text(m.get("content")) for m in msgs if m.get("role") != "system")
    model = model if model in NAMES else "auto"
    scope = "gw:" + hashlib.sha256(f"{system}\n{model}".encode()).hexdigest()[:12]
    base = {"scope": scope, "ask": ask, "effort": "", "mask": False}
    s = screen.score(read)
    if s["score"] >= screen.ARM:
        return {**base, "to": "refuse", "why": "screen: " + "; ".join(f"{k} {t!r}" for k, _, t in s["hits"][:2])}
    if len(users) == 1:  # a follow-up depends on the turns before it, so only first questions are cached
        hit = semcache.get(ask, scope)
        if hit:
            return {**base, "to": "cache", "answer": hit["a"], "why": f"same meaning ({hit['score']:.2f}) as {hit['q'][:50]!r}"}
    has_local = not local.usable()
    private = bool(egress.pii(read) or egress.secrets(read, refs=False))
    if model != "auto":
        to, why = model, "asked for by name"
    elif private and has_local:
        to, why = "local", "personal data or a secret: kept on this machine"
    else:
        r = sense.rung(ask)
        to = "local" if has_local and r["model"] == "haiku" else r["model"]
        why = r["why"]
    if to == "local" and not has_local:
        to, why = "haiku", why + "; no local model configured"
    eff = "" if to == "local" else think.effort_for(ask)
    return {**base, "to": to, "effort": eff, "mask": private and to != "local", "why": why}


def answer(p: dict, messages: list) -> dict:
    """{"text", "model", "cost"} or {"error", "status"} for a plan."""
    from deck.brace import cascade, local, semcache
    from deck.sessions import paid
    if p["to"] == "refuse":
        return {"text": f"deck gateway refused this request: {p['why']}", "model": "deck-screen", "cost": 0.0,
                "finish": "content_filter"}
    if p["to"] == "cache":
        return {"text": p["answer"], "model": "deck-cache", "cost": 0.0}
    if p["to"] == "local":
        got = local.chat([m for m in messages if isinstance(m, dict)])
        if got.get("error"):
            return {"error": got["error"], "status": 502}
        out = {"text": got["answer"], "model": "local:" + got["model"], "cost": 0.0}
    else:
        if not paid.on("gateway"):
            return {"error": f"this request needs {p['to']} ({p['why']}), and cloud calls are off: the user runs "
                             "`deck paid on gateway` to allow them, or configures a local model", "status": 503}
        prompt, keys = egress.redact(flat(messages)) if p["mask"] else (flat(messages), {})
        got = cascade._call(p["to"], prompt, p["effort"]) if p["effort"] else cascade._call(p["to"], prompt)
        if not got or got.get("error"):
            return {"error": (got or {}).get("error") or "no call ran (claude not on PATH, or DECK_NO_LAUNCH)",
                    "status": 502}
        out = {"text": egress.restore(got["answer"], keys), "model": p["to"], "cost": float(got.get("cost") or 0)}
    if out["text"].strip() and p.get("ask"):
        semcache.put(p["ask"], out["text"], p["scope"], out["model"])
    return out


def complete(body: dict) -> tuple:
    """(status, OpenAI chat.completion dict) for one request body."""
    msgs = body.get("messages")
    if not isinstance(msgs, list) or not msgs:
        return 400, {"error": {"message": "messages is required", "type": "invalid_request_error"}}
    t0 = sense.clock()
    p = plan(msgs, str(body.get("model") or "auto"))
    ms = sense.since(t0)
    got = answer(p, msgs)
    sense.log("gateway", p["to"], ms, why=p["why"][:160], effort=p["effort"], masked=p["mask"],
              cost=got.get("cost", 0.0), ok=not got.get("error"))
    if got.get("error"):
        return got["status"], {"error": {"message": got["error"], "type": "deck_gateway"}}
    return 200, {"id": "deck-" + secrets.token_hex(6), "object": "chat.completion", "created": int(time.time()),
                 "model": got["model"], "deck_route": {"to": p["to"], "why": p["why"], "effort": p["effort"]},
                 "choices": [{"index": 0, "message": {"role": "assistant", "content": got["text"]},
                              "finish_reason": got.get("finish", "stop")}],
                 "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}}


class Handler(BaseHTTPRequestHandler):
    key = ""

    def log_message(self, *a):
        pass

    def _send(self, status: int, obj: dict) -> None:
        data = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _ok(self) -> bool:
        if not secrets.compare_digest(self.headers.get("Authorization", ""), f"Bearer {self.key}"):
            self._send(401, {"error": {"message": "the bearer key is DECK_HOME/gateway_token", "type": "auth"}})
            return False
        return True

    def do_GET(self):
        if not self._ok():
            return
        if self.path.rstrip("/") == "/v1/models":
            return self._send(200, {"object": "list", "data": [{"id": n, "object": "model", "owned_by": "deck"}
                                                               for n in NAMES]})
        self._send(404, {"error": {"message": "only /v1/models and /v1/chat/completions"}})

    def do_POST(self):
        if not self._ok():
            return
        if self.path.rstrip("/") != "/v1/chat/completions":
            return self._send(404, {"error": {"message": "only /v1/chat/completions"}})
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        except ValueError:
            return self._send(400, {"error": {"message": "the body is not JSON"}})
        if body.get("stream"):
            return self._send(400, {"error": {"message": "stream is not supported; send stream: false"}})
        self._send(*complete(body if isinstance(body, dict) else {}))


def server(port: int = PORT) -> ThreadingHTTPServer:
    Handler.key = token()
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def serve(port: int = PORT) -> int:
    from deck.brace import local
    from deck.sessions import paid
    srv = server(port)
    print(f"deck gateway on http://127.0.0.1:{port}/v1 (model \"auto\" routes); key: {store.path('gateway_token')}")
    print(f"local model: {'yes' if not local.usable() else 'none'}; cloud calls: "
          f"{'on' if paid.on('gateway') else 'off (deck paid on gateway)'}. Ctrl+C stops it.")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0

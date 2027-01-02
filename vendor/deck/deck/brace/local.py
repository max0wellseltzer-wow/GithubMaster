"""A local model as the free first rung: routine asks never leave the machine and cost nothing.

Any server that speaks the OpenAI chat API on this machine works: Ollama (`ollama serve`, port 11434), LM Studio
(port 1234), llama.cpp's llama-server, vLLM. Nothing is configured by default, so nothing here runs until Max
names one in DECK_HOME/config.json:

    "local_model": {"url": "http://127.0.0.1:11434/v1", "model": "qwen2.5-coder:7b"}

    deck router local            is it up, and which models it serves
    deck router local ask "Q"    one answer from it

deck cascade puts the rung `local` first when one is configured (`--rungs local,haiku,...` by hand otherwise), and
the gateway sends routine asks to it. Only loopback and private-network addresses are used unless
"local_model": {"remote_ok": true}: an address on the internet is not local, and the text would leave the machine.
Standard library only (urllib).
"""
import ipaddress
import json
import socket
import time
import urllib.error
import urllib.parse
import urllib.request

from deck.base import store

TIMEOUT = 120


def conf() -> dict:
    c = store.config().get("local_model")
    return c if isinstance(c, dict) and c.get("url") and c.get("model") else {}


def _private(url: str) -> bool:
    host = urllib.parse.urlparse(url).hostname or ""
    if host == "localhost":
        return True
    try:
        infos = socket.getaddrinfo(host, None)
    except OSError:
        return False
    try:
        return all(ipaddress.ip_address(i[4][0]).is_private or ipaddress.ip_address(i[4][0]).is_loopback for i in infos)
    except ValueError:
        return False


def usable() -> str:
    """"" when a local model is configured and allowed, else why not."""
    c = conf()
    if not c:
        return 'no local model configured ("local_model": {"url": ..., "model": ...} in config.json)'
    if not c.get("remote_ok") and not _private(c["url"]):
        return f"{c['url']} is not on this machine or network; set \"remote_ok\": true to use it anyway"
    return ""


def _req(path: str, body: dict | None = None, timeout: float = TIMEOUT) -> dict:
    c = conf()
    url = c["url"].rstrip("/") + path
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"},
                                 method="POST" if data else "GET")
    if c.get("key"):  # some servers want any bearer; never a paid provider's key (see usable)
        req.add_header("Authorization", f"Bearer {c['key']}")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # local: never through a proxy
    with opener.open(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8") or "{}")


def models() -> list:
    return [str(m.get("id")) for m in (_req("/models", timeout=5).get("data") or []) if isinstance(m, dict)]


def chat(messages: list, model: str = "", max_tokens: int = 0, temperature=None) -> dict:
    """{"answer", "model", "ms"}; {"error"} when the server is down or refuses."""
    why = usable()
    if why:
        return {"error": why}
    body = {"model": model or conf()["model"], "messages": messages, "stream": False}
    if max_tokens:
        body["max_tokens"] = int(max_tokens)
    if temperature is not None:
        body["temperature"] = temperature
    t0 = time.perf_counter()
    try:
        res = _req("/chat/completions", body)
    except (OSError, ValueError, urllib.error.URLError) as e:
        return {"error": f"local model: {e}"}
    try:
        text = res["choices"][0]["message"]["content"] or ""
    except (KeyError, IndexError, TypeError):
        return {"error": "local model: no answer in its reply"}
    return {"answer": text, "model": body["model"], "ms": round((time.perf_counter() - t0) * 1000)}


def ask(text: str) -> dict:
    return chat([{"role": "user", "content": text}])


def main(a: list) -> int:
    why = usable()
    if why:
        print(why)
        return 1
    if a and a[0] == "ask":
        q = " ".join(a[1:])
        if not q:
            print('deck router local ask "QUESTION"')
            return 2
        got = ask(q)
        print(got.get("answer") if not got.get("error") else got["error"])
        return 0 if not got.get("error") else 1
    try:
        ms = models()
    except (OSError, ValueError, urllib.error.URLError) as e:
        print(f"local model at {conf()['url']}: down ({e})")
        return 1
    c = conf()
    print(f"local model at {c['url']}: up; serves {', '.join(ms) or 'nothing listed'}; Deck uses {c['model']}"
          + ("" if c["model"] in ms or not ms else " (NOT among them)"))
    return 0

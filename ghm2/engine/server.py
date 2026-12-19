"""`ghm serve`: the dashboard (apps/ui) at /, the api at /api/<name>, POST /api/run for one of api.SERVED.
Every /api call carries the token kept in <data>/token (header X-GHM-Token or ?token=)."""

from __future__ import annotations

import hmac
import http.server
import json
import os
import secrets
import socket
import subprocess
import sys
import urllib.parse
from pathlib import Path

from engine import api, place


def token() -> str:
    path = place.data() / "token"
    if not path.is_file():
        place.data().mkdir(parents=True, exist_ok=True)
        path.write_text(secrets.token_urlsafe(18), encoding="utf-8")
        if os.name != "nt":
            path.chmod(0o600)
    return path.read_text(encoding="utf-8").strip()


def handler(ui: Path, key: str):
    class Door(http.server.SimpleHTTPRequestHandler):
        extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".webmanifest": "application/manifest+json",
                          ".svg": "image/svg+xml", ".js": "text/javascript", ".css": "text/css"}
        timeout = 30
        log_message = staticmethod(lambda *_: None)

        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(ui), **kwargs)

        def seal_headers(self):
            if self.path.split("?")[0] in ("/", "/index.html", "/sw.js"):
                self.send_header("Cache-Control", "no-cache")
            http.server.SimpleHTTPRequestHandler.end_headers(self)

        def reply(self, code: int, body: object) -> None:
            payload = json.dumps(body, default=str).encode("utf-8")
            self.send_response(code)
            for name, value in (("Content-Type", "application/json"), ("Content-Length", str(len(payload))),
                                ("Cache-Control", "no-store")):
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(payload)

        def trusted(self, query: dict) -> bool:
            given = self.headers.get("X-GHM-Token")
            if not given:
                given = (query.get("token") or [""])[0]
            return hmac.compare_digest(given.encode("utf-8", "replace"), key.encode("utf-8"))

        def fetch(self):
            url = urllib.parse.urlparse(self.path)
            if not url.path.startswith("/api/"):
                return super().do_GET()
            query = urllib.parse.parse_qs(url.query)
            if not self.trusted(query):
                return self.reply(401, {"error": "the token is missing or wrong: open the address ghm serve printed"})
            try:
                self.reply(200, api.answer(url.path[5:], query.get("arg", [])))
            except (Exception, SystemExit) as error:
                self.reply(400, {"error": str(error)})

        def submit(self):
            url = urllib.parse.urlparse(self.path)
            if url.path != "/api/run":
                return self.reply(404, {"error": "not found"})
            if not self.trusted(urllib.parse.parse_qs(url.query)):
                return self.reply(401, {"error": "the token is missing or wrong"})
            try:
                size = int(self.headers.get("Content-Length") or 0)
                if not 0 <= size <= 65536:
                    return self.reply(413, {"error": "the request body is too large"})
                words = json.loads(self.rfile.read(size) or b"{}").get("args", [])
            except (ValueError, AttributeError, OSError):
                words = []
            if not isinstance(words, list) or not words or words[0] not in api.SERVED or not all(isinstance(w, str) for w in words):
                return self.reply(400, {"error": f"the dashboard may run only: {', '.join(sorted(api.SERVED))}"})
            done = subprocess.run([sys.executable, "-B", str(place.GHM2 / "ghm.py"), *words], capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=3600)
            self.reply(200, {"code": done.returncode, "output": done.stdout + done.stderr})

    for wire, own in (("do_GET", Door.fetch), ("do_POST", Door.submit), ("end_headers", Door.seal_headers)):
        setattr(Door, wire, own)      # http.server's fixed names, bound here: the methods keep ghm2's own
    return Door


def serve(port: int, lan: bool) -> int:
    ui, key = place.home() / "apps" / "ui", token()
    if not ui.is_dir():
        raise SystemExit(f"REFUSED: the dashboard is not in {ui}. Run: ghm update")
    server = http.server.ThreadingHTTPServer(("0.0.0.0" if lan else "127.0.0.1", port), handler(ui, key))
    where = "127.0.0.1"
    if lan:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            try:
                probe.connect(("10.255.255.255", 1))
                where = probe.getsockname()[0]
            except OSError:
                pass
        print("LAN mode: anyone on this network who has the address below can run GithubMaster here. Keep it private.")
    print(f"GithubMaster dashboard: http://{where}:{port}/?token={key}\nCtrl+C stops it.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0

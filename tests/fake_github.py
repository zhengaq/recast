"""A stand-in for api.github.com, for the update tests.

    python fake_github.py <port> <release folder> [<log file>]

Serves the three requests Recast's updater makes, from the files in the
release folder (which holds release.json and the files it lists). The file
"mode.txt" in that folder changes how it answers: ok, private, 401, 404, 500,
ratelimit, elsewhere:<port> (redirect to another host), corrupt (one byte of
recast.py is changed on the way out).

Like GitHub with a public repository, it answers a request that carries no
token, and refuses one that carries a token it does not know (the one it knows
is "good-token"). In the mode "private" it answers 404 without a token.
"""
import json
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PORT, FOLDER = int(sys.argv[1]), Path(sys.argv[2])
LOG = Path(sys.argv[3]) if len(sys.argv) > 3 else None
SHA = "0123456789abcdef0123456789abcdef01234567"
REPO = "/repos/zhengaq/recast"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def answer(self, code, body=b"", headers=()):
        self.send_response(code)
        for key, value in headers:
            self.send_header(key, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        if LOG:
            with open(LOG, "a", encoding="utf-8") as log:
                log.write(json.dumps({"path": self.path, "headers": dict(self.headers)}) + "\n")
        try:
            mode = (FOLDER / "mode.txt").read_text().strip()
        except OSError:
            mode = "ok"
        sent = self.headers.get("Authorization")
        if mode == "401" or sent not in (None, "Bearer good-token"):
            return self.answer(401, b'{"message":"Bad credentials"}')
        if mode == "404" or (mode == "private" and sent is None):
            return self.answer(404, b'{"message":"Not Found"}')
        if mode == "500":
            return self.answer(500, b"oops")
        if mode == "ratelimit":
            return self.answer(403, b"{}", [("x-ratelimit-remaining", "0")])
        if mode.startswith("elsewhere:"):
            return self.answer(302, b"", [("Location", f"http://localhost:{mode[10:]}{self.path}")])
        if url.path == f"{REPO}/commits/main":
            if self.headers.get("Accept") != "application/vnd.github.sha":
                return self.answer(415, b"wrong accept")
            return self.answer(200, SHA.encode())
        prefix = f"{REPO}/contents/"
        if url.path.startswith(prefix):
            name = urllib.parse.unquote(url.path[len(prefix):])
            asked = urllib.parse.parse_qs(url.query).get("ref", [""])[0]
            path = FOLDER / name
            if asked != SHA or "/" in name or not path.is_file() \
                    or self.headers.get("Accept") != "application/vnd.github.raw+json":
                return self.answer(404, b'{"message":"Not Found"}')
            data = path.read_bytes()
            if mode == "corrupt" and name == "recast.py":
                data = data[:100] + bytes([data[100] ^ 1]) + data[101:]
            return self.answer(200, data)
        return self.answer(404, b'{"message":"Not Found"}')


ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()

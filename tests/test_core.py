"""Core tests that run anywhere: hotkey parsing, config, and the API backend
against a local mock of the Messages streaming endpoint (real SDK, fake server)."""
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

sys.path.insert(0, sys.argv[1])
os.environ["APPDATA"] = sys.argv[2]
import recast  # noqa: E402

# ---- hotkeys --------------------------------------------------------------
assert recast.parse_hotkey("ctrl+alt+space") == (0x2 | 0x1, 0x20)
assert recast.parse_hotkey("Ctrl + Alt + Shift + Space") == (0x7, 0x20)
assert recast.parse_hotkey("win+shift+e") == (0x8 | 0x4, ord("E"))
assert recast.parse_hotkey("ctrl+f9") == (0x2, 0x78)
for bad in ("space", "ctrl+alt", "ctrl+a+b", "ctrl+nope"):
    try:
        recast.parse_hotkey(bad)
    except ValueError:
        pass
    else:
        raise AssertionError(bad)
assert recast.pretty_hotkey("ctrl+alt+space") == "Ctrl+Alt+Space"
print("hotkeys ok")

# ---- config ---------------------------------------------------------------
cfg = recast.load_config()
assert cfg == recast.DEFAULTS
cfg["api_key"] = "k"
cfg["junk"] = 1
recast.save_config(cfg)
again = recast.load_config()
assert again["api_key"] == "k" and "junk" not in again
recast.config_path().write_text("{broken", encoding="utf-8")
assert recast.load_config() == recast.DEFAULTS
print("config ok")

# ---- API backend against a mock server -------------------------------------
seen = []


def sse(event, data):
    return f"event: {event}\ndata: {json.dumps(data)}\n\n".encode()


class Handler(BaseHTTPRequestHandler):
    mode = "ok"

    def log_message(self, *args):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["content-length"])))
        seen.append((self.path, dict(self.headers), body))
        if Handler.mode == "auth":
            payload = json.dumps({"type": "error", "error": {"type": "authentication_error", "message": "invalid x-api-key"}}).encode()
            self.send_response(401)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return
        stop = "refusal" if Handler.mode == "refusal" else "end_turn"
        self.send_response(200)
        self.send_header("content-type", "text/event-stream")
        self.end_headers()
        usage = {"input_tokens": 5, "output_tokens": 1}
        out = [
            sse("message_start", {"type": "message_start", "message": {
                "id": "msg_1", "type": "message", "role": "assistant", "model": body["model"],
                "content": [], "stop_reason": None, "stop_sequence": None, "usage": usage}}),
            sse("content_block_start", {"type": "content_block_start", "index": 0,
                                        "content_block": {"type": "thinking", "thinking": "", "signature": ""}}),
            sse("content_block_delta", {"type": "content_block_delta", "index": 0,
                                        "delta": {"type": "signature_delta", "signature": "abc"}}),
            sse("content_block_stop", {"type": "content_block_stop", "index": 0}),
            sse("content_block_start", {"type": "content_block_start", "index": 1,
                                        "content_block": {"type": "text", "text": ""}}),
        ]
        for piece in ("Could you ", "take a look ", "at this?"):
            out.append(sse("content_block_delta", {"type": "content_block_delta", "index": 1,
                                                   "delta": {"type": "text_delta", "text": piece}}))
        out += [
            sse("content_block_stop", {"type": "content_block_stop", "index": 1}),
            sse("message_delta", {"type": "message_delta", "delta": {"stop_reason": stop, "stop_sequence": None},
                                  "usage": {"output_tokens": 9}}),
            sse("message_stop", {"type": "message_stop"}),
        ]
        self.wfile.write(b"".join(out))


server = HTTPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
os.environ["ANTHROPIC_BASE_URL"] = f"http://127.0.0.1:{server.server_port}"
for name in ("HTTPS_PROXY", "HTTP_PROXY", "https_proxy", "http_proxy", "ALL_PROXY", "all_proxy"):
    os.environ.pop(name, None)
os.environ["NO_PROXY"] = "127.0.0.1"


def run(cfg, mode="light"):
    backend = recast.ApiBackend(cfg)
    return "".join(backend.stream(recast.MODES[mode], recast.draft_message("帮我看看这个"), mode, lambda: False))


base = dict(recast.DEFAULTS, api_key="sk-test")
assert run(base) == "Could you take a look at this?"
path, headers, body = seen[-1]
print("opus path:", path, "| beta header:", headers.get("anthropic-beta"), "| fallbacks:", body.get("fallbacks"),
      "| output_config:", body.get("output_config"), "| stream:", body.get("stream"), "| max_tokens:", body["max_tokens"])
assert body["fallbacks"] == "default" and "server-side-fallback-2026-07-01" in headers.get("anthropic-beta", "")
assert body["output_config"] == {"effort": "medium"} and body["system"] == recast.PROMPT_LIGHT
assert body["model"] == "claude-opus-5-6", body["model"]      # the default is Opus 5.6 by its full name
assert body["messages"] == [{"role": "user", "content": "<draft>\n帮我看看这个\n</draft>"}]
assert "thinking" not in body and "temperature" not in body

haiku = dict(base, model="haiku", effort="low")
assert run(haiku) == "Could you take a look at this?"
path, headers, body = seen[-1]
assert body["model"] == "claude-haiku-5-5" and body["output_config"] == {"effort": "low"}
assert run(dict(base, model="claude-sonnet-5")) and seen[-1][2]["model"] == "claude-sonnet-5"
print("haiku path:", path, "| beta header:", headers.get("anthropic-beta"), "| fallbacks:", body.get("fallbacks"))
assert "fallbacks" not in body and headers.get("anthropic-beta") is None

# The three models in the window, and the short names that can still be typed.
assert [value for value, _ in recast.MODEL_CHOICES] == ["sonnet", "claude-opus-5-5", "claude-opus-5-6"]
assert [recast.model_label(value) for value, _ in recast.MODEL_CHOICES] == ["Sonnet", "Opus 5.5", "Opus 5.6"]
assert recast.model_label("haiku") == "Haiku" and recast.model_label("opus") == "Opus"
assert recast.model_label("claude-opus-5") == "claude-opus-5"
for chosen, sent in (("sonnet", "claude-sonnet-5-6"), ("claude-opus-5-5", "claude-opus-5-5"),
                     ("claude-opus-5-6", "claude-opus-5-6"), ("opus", "claude-opus-5-6"),
                     ("Opus 5.5", "claude-opus-5-5"), ("opus5.6", "claude-opus-5-6")):
    assert run(dict(base, model=chosen)) == "Could you take a look at this?"
    path, headers, body = seen[-1]
    assert body["model"] == sent, (chosen, body["model"])
    assert body["fallbacks"] == "default" and "server-side-fallback-2026-07-01" in headers.get("anthropic-beta", "")
print("window models reach the API as:", "sonnet -> claude-sonnet-5-6, claude-opus-5-5, claude-opus-5-6")
# A saved "opus" from version 15 or earlier becomes Opus 5.6; other saved names are kept.
def stored_model(**stored):
    recast.config_path().write_text(json.dumps(stored), encoding="utf-8")
    loaded = recast.load_config()
    recast.config_path().unlink()
    return loaded["model"], loaded["config_version"]
assert stored_model(config_version=2, model="opus") == ("claude-opus-5-6", 3)
assert stored_model(model="Opus") == ("claude-opus-5-6", 3)
assert stored_model(config_version=3, model="opus") == ("opus", 3)          # typed under Other later: kept
assert stored_model(config_version=2, model="haiku") == ("haiku", 3)
assert stored_model(config_version=2, model="sonnet") == ("sonnet", 3)
assert stored_model(config_version=2, model="claude-opus-5-5") == ("claude-opus-5-5", 3)
assert stored_model(config_version=2) == ("claude-opus-5-6", 3)
print("saved model from an older version: opus -> claude-opus-5-6, others kept")

assert run(base, "deep") and seen[-1][2]["system"] == recast.PROMPT_DEEP

# cancel mid-stream
backend = recast.ApiBackend(base)
flag = {"stop": False}
got = []
for piece in backend.stream("s", "u", "light", lambda: flag["stop"]):
    got.append(piece)
    flag["stop"] = True
assert got == ["Could you "], got

for mode, expect in (("refusal", "declined"), ("auth", "rejected")):
    Handler.mode = mode
    try:
        run(base)
    except recast.RecastError as exc:
        assert expect in str(exc), exc
        print(f"{mode}: {exc}")
    else:
        raise AssertionError(mode)
Handler.mode = "ok"

# no credentials at all
os.environ.pop("ANTHROPIC_API_KEY", None)
os.environ.pop("ANTHROPIC_AUTH_TOKEN", None)
try:
    run(dict(base, api_key=""))
except recast.RecastError as exc:
    print("no key:", exc)
else:
    raise AssertionError("expected an error without credentials")
print("api backend ok")


# ---- history store (v6)
import json as _json, time as _time
h = recast.History(24)
assert h.entries == [] and not recast.history_path().exists()
h.add("light", "opus", "draft one", "Result one")
h.add("light", "opus", "draft one", "Result one, again")        # same draft rerun: replaced
h.add("deep", "opus", "draft one", "Result deep")
h.add("light", "sonnet", "口述的草稿", "Spoken result", dictated=True)
assert [e["result"] for e in h.entries] == ["Result one, again", "Result deep", "Spoken result"]
h.mark_inserted("draft one", "Result deep, edited")
assert h.entries[1]["inserted"] and h.entries[1]["result"] == "Result deep, edited" and not h.entries[0]["inserted"]
h.entries[0]["at"] -= 25 * 3600; h.save()
again = recast.History(24)                                      # reading it back drops what is too old
assert [e["result"] for e in again.entries] == ["Result deep, edited", "Spoken result"], again.entries
assert len(_json.loads(recast.history_path().read_text(encoding="utf-8"))) == 2
assert "口述的草稿" in recast.history_path().read_text(encoding="utf-8")
again.set_hours(0)
assert again.entries == [] and not recast.history_path().exists()
again.add("light", "opus", "x", "y")
assert again.entries == [] and not recast.history_path().exists()
recast.history_path().write_text("not json", encoding="utf-8")
assert recast.History(24).entries == []                         # a damaged file is not fatal
assert not recast.history_path().exists()                       # and is cleared away
assert recast.when_text(_time.time()) == _time.strftime("%H:%M")
assert recast.when_text(_time.time() - 86400).startswith("Yesterday ")
assert recast.one_line("a\n b   c", 10) == "a b c" and recast.one_line("x" * 30, 10) == "x" * 9 + "…"
print("history ok")

# ---- the tray mark (the logo, drawn in code) -------------------------------
for size in (16, 20, 24, 32, 48):
    pixels = recast.icon_pixels(size)
    assert len(pixels) == size * size * 4

    def at(x, y, pixels=pixels, size=size):     # x and y on the logo's 64-unit grid
        i = (int(y * size / 64) * size + int(x * size / 64)) * 4
        return tuple(pixels[i:i + 4])
    assert at(0.5, 0.5)[3] == 0 and at(63.5, 63.5)[3] == 0, "the corners are rounded off"
    assert at(32, 55) == (0x58, 0x56, 0xd6, 255), "plain tile below the lines"
    line, crest, trough = at(32, 43.5), at(22.3, 20), at(32, 29)
    assert min(line[:3]) > 215, ("the straight line is bright", size, line)
    for wave in (crest, trough):                # the wave is there, and fainter than the line
        assert wave[2] > 0xd6 and wave[0] > 0x58 + 40 and wave[0] < line[0], (size, wave, line)
    assert at(22.3, 29)[:3] == (0x58, 0x56, 0xd6) or size < 24, "no wave under a crest"
assert recast.icon_pixels(16, "#8a8a96") != recast.icon_pixels(16), "paused is another colour"
print("tray mark ok")

"""Voice input without a microphone: splitting, joining, the one-time setup
against a local web server (with a tampered download too), and real
transcription of sample clips. Args: recast dir, scratch dir, folder holding
the two model archives and sample wavs (see README in tests)."""
import array, hashlib, http.server, json, os, shutil, sys, threading, time, wave
sys.path.insert(0, sys.argv[1]); scratch, assets = sys.argv[2], sys.argv[3]
os.environ["APPDATA"] = scratch; os.environ["LOCALAPPDATA"] = scratch
import recast

# ---- joining and splitting
assert recast.join_speech(["帮我看看", "why it fails", "然后", "告诉我"]) == "帮我看看why it fails然后告诉我"
assert recast.join_speech(["Could you check", "the build?"]) == "Could you check the build?"
assert recast.join_speech(["", "  hi "]) == "hi"
assert recast.split_speech(array.array("h", [0] * 16000 * 3)) == []           # silence
assert recast.split_speech(array.array("h", [40, -35] * 16000)) == []         # hiss only
import math
tone = lambda sec, amp=9000: [int(amp * math.sin(i / 8)) for i in range(int(16000 * sec))]
long = array.array("h")
for _ in range(9):                      # nine 7-second phrases with half-second gaps
    long.extend(tone(7)); long.extend([0] * 8000)
pieces = recast.split_speech(long)
assert len(pieces) >= 3 and all(len(p) / 16000 <= 26.5 for p in pieces), [len(p) / 16000 for p in pieces]
assert abs(sum(len(p) for p in pieces) / 16000 - 67) < 1.5, sum(len(p) for p in pieces) / 16000
assert all(abs(p[0]) < 0.02 and abs(p[-1]) < 0.02 for p in pieces), "a cut landed inside a phrase"
print("split ok:", [round(len(p) / 16000, 1) for p in pieces])

# ---- setup from a local server; the archive names and hashes are the real ones
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
os.chdir(assets)
server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Quiet)
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{server.server_port}/"
real = {k: dict(v) for k, v in recast.VOICE_MODELS.items()}
for name, model in recast.VOICE_MODELS.items():
    model["url"] = base + model["url"].rsplit("/", 1)[1]
voice = recast.Voice()
assert not voice.ready("fast")
said = []
voice.setup("fast", said.append, lambda: False)
assert voice.package_ready() and voice.model_ready("fast") and voice.ready("fast"), said
assert sorted(p.name for p in voice.model_dir("fast").iterdir()) == ["model.int8.onnx", "ready.txt", "tokens.txt"]
assert not list(recast.voice_dir().glob("*.download")), "the archive was left behind"
assert any("Downloading" in s for s in said) and any("Unpacking" in s for s in said), said
print("setup ok:", said[0], "|", said[-1])

# a download that is not the expected file is refused and leaves nothing usable
recast.VOICE_MODELS["accurate"]["url"] = recast.VOICE_MODELS["fast"]["url"]
try:
    voice.setup("accurate", lambda s: None, lambda: False); raise SystemExit("tampered file accepted")
except recast.RecastError as exc:
    assert "not the file Recast expects" in str(exc), exc
assert not voice.model_ready("accurate") and not list(voice.model_dir("accurate").glob("*.onnx"))
print("tampered download refused")
recast.VOICE_MODELS["accurate"]["url"] = base + real["accurate"]["url"].rsplit("/", 1)[1]
if "--accurate" in sys.argv:
    t = time.time(); voice.setup("accurate", lambda s: None, lambda: False)
    assert voice.ready("accurate"); print("accurate model set up in", round(time.time() - t), "s")

# ---- real transcription
def pcm(path):
    w = wave.open(path); assert w.getframerate() == 16000 and w.getnchannels() == 1, path
    return w.readframes(w.getnframes())
for name in (["fast", "accurate"] if voice.ready("accurate") else ["fast"]):
    for clip, expect in (("zh.wav", "点至下午"), ("mixed.wav", "monday"), ("en.wav", "tribal")):
        t = time.time(); text = voice.transcribe(name, pcm(os.path.join(assets, clip)))
        assert expect in text.lower(), (name, clip, text)
        print(f"{name:9}{clip:10}{time.time() - t:5.1f}s  {text}")
assert voice.transcribe("fast", b"\x00\x00" * 16000) == ""
print("voice ok")

"""Claude Code backend against a stand-in `claude` that speaks stream-json
and keeps a signed-in flag. Args: recast dir, APPDATA dir. Needs the fake CLI
at /tmp/fakecc/claude (tests/fake-claude/claude) first on PATH."""
import json, os, sys, threading, time
sys.path.insert(0, sys.argv[1]); os.environ["APPDATA"] = sys.argv[2]
import recast
AUTH = "/tmp/fakecc/auth.json"; os.environ["FAKE_AUTH_FILE"] = AUTH
def signed(flag): json.dump({"loggedIn": flag, "email": "tester@example.com", "subscriptionType": "max"}, open(AUTH, "w"))
signed(True)
cfg = dict(recast.DEFAULTS)
assert cfg["backend"] == "claude_code" and cfg["model"] == "claude-opus-5-6" and cfg["effort"] == "medium"
b = recast.make_backend(cfg)
assert isinstance(b, recast.ClaudeCodeBackend)
run = lambda backend=b: list(backend.stream(recast.PROMPT_LIGHT, recast.draft_message("帮我看看这个"), "light", lambda: False))
os.environ["FAKE_MODE"] = "stream"
assert run() == ["Could you ", "take a look ", "at this?"], run()
args = json.load(open("/tmp/fakecc/last_args.json")); sent = json.load(open("/tmp/fakecc/last_in.json"))
print("args:", [a if "tmp" not in a else "<file>" for a in args])
assert sent["prompt"] == "<draft>\n帮我看看这个\n</draft>" and sent["system_len"] == len(recast.PROMPT_LIGHT)
assert args[args.index("--tools") + 1] == "" and args[args.index("--effort") + 1] == "medium"
assert args[args.index("--model") + 1] == "claude-opus-5-6"

# model choice reaches the CLI; a wrong name comes back as a readable error
for model in ("sonnet", "claude-opus-5-5", "claude-opus-5-6", "opus", "haiku"):
    assert run(recast.make_backend(dict(cfg, model=model, effort="low")))
    args = json.load(open("/tmp/fakecc/last_args.json"))
    assert args[args.index("--model") + 1] == model and args[args.index("--effort") + 1] == "low"
assert run(recast.make_backend(dict(cfg, model="opus5.5")))       # a loosely typed name is tidied
args = json.load(open("/tmp/fakecc/last_args.json")); assert args[args.index("--model") + 1] == "claude-opus-5-5"
try: run(recast.make_backend(dict(cfg, model="gpt-9"))); raise AssertionError
except recast.RecastError as e:
    assert "gpt-9" in str(e) and "Sonnet, Opus 5.5 or Opus 5.6" in str(e) and "2.1.354" not in str(e) and e.action == ""
    print("bad model:", str(e).replace("\n", " | "))

os.environ["FAKE_MODE"] = "final-only"
assert run() == ["Could you take a look at this?"]
os.environ["FAKE_MODE"] = "error"
try: run(); raise AssertionError
except recast.SignInNeeded as e: print("error:", str(e).replace("\n", " | "))
os.environ["FAKE_MODE"] = "slow"
t = time.time(); stop = {"v": False}
threading.Timer(0.5, lambda: stop.update(v=True)).start()
assert list(b.stream("s", "u", "light", lambda: stop["v"])) == [] and time.time() - t < 3
print("cancel took %.1fs" % (time.time() - t))
assert not [f for f in os.listdir("/tmp") if f.startswith("tmp") and f.endswith(".txt")], "prompt file left behind"
os.environ["FAKE_MODE"] = "stream"

# account: status, a rewrite while signed out, sign-in, status again
info = b.account()
assert info["state"] == "signed_in" and info["email"] == "tester@example.com" and info["plan"] == "max" \
    and info["where"] == "Windows", info
signed(False)
assert b.account()["state"] == "signed_out"
try: run(); raise AssertionError
except recast.SignInNeeded as e:
    assert e.action == "sign_in"; print("signed out:", str(e).replace("\n", " | "))
assert b.sign_in() == 0
assert json.load(open("/tmp/fakecc/last_login.json")) == ["auth", "login", "--claudeai"]
assert b.account()["state"] == "signed_in" and run()
print("account ok:", b.account())
# an answer that is not the expected JSON is reported, not guessed at
assert recast.ClaudeCodeBackend._read_account("error: unknown command 'auth'", "Windows")["state"] == "unknown"
assert recast.ClaudeCodeBackend._read_account('banner\n{"loggedIn": true, "authMethod": "claude.ai"}\n', "WSL") \
    == {"state": "signed_in", "where": "WSL", "detail": "", "method": "claude.ai"}

os.environ["PATH"] = "/usr/bin:/bin"; os.environ["HOME"] = "/tmp/nohome"
try: run(); raise AssertionError
except recast.ClaudeCodeMissing as e:
    assert e.action == "install"; print("missing:", e)
assert b.account()["state"] == "missing"
print("claude code backend ok")

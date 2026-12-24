"""Claude Code inside WSL: the bash script Recast sends, run for real with a
stand-in `claude`, first through plain bash and then through a stand-in wsl.exe.
Args: recast dir, APPDATA dir. Needs /tmp/wslhome/.local/bin/claude (the fake
CLI), an empty /tmp/nohome and /tmp/fakewsl/wsl.exe."""
import glob, json, os, sys, threading, time
sys.path.insert(0, sys.argv[1]); os.environ["APPDATA"] = sys.argv[2]
import recast

os.environ["PATH"] = "/usr/bin:/bin"
os.environ["HOME"] = "/tmp/wslhome"
assert recast.find_claude_code() is None
before = set(glob.glob("/tmp/tmp.*"))
last = lambda name: json.load(open(f"/tmp/fakecc/last_{name}.json"))

def run(cfg, system=recast.PROMPT_LIGHT, user="hi", stop=lambda: False):
    return list(recast.make_backend(cfg).stream(system, user, "light", stop))

# ---- 1. the script itself, through plain bash -------------------------------
recast.WSL_COMMAND = ["bash", "-l", "-s"]
cfg = dict(recast.DEFAULTS)
os.environ["FAKE_MODE"] = "stream"
draft = recast.draft_message("帮我看看这个 $HOME `whoami` \"quoted\" 'single'\\n\nEOF\nRECAST_END_\r\nlast line, no newline")
assert run(cfg, user=draft) == ["Could you ", "take a look ", "at this?"]
assert last("in")["prompt"] == draft.replace("\r\n", "\n"), last("in")["prompt"]
assert last("in")["system_len"] == len(recast.PROMPT_LIGHT) + 1   # heredoc adds the final newline
args = last("args")
assert args[args.index("--tools") + 1] == "" and args[args.index("--effort") + 1] == "medium"
assert args[args.index("--model") + 1] == "claude-opus-5-6"
print("script ok; args:", [a if "tmp" not in a else "<file>" for a in args])

nasty = "Keep $PATH, `ls`, $(id), 'q', \"dq\", \\ and\nEOF\n  indented\n\ttab\n中文"
run(cfg, system=nasty, user="x")
assert last("in")["system_len"] == len(nasty) + 1, last("in")
cfg2 = dict(cfg, model="claude-son'net; touch /tmp/fakewsl/pwned", effort="$(touch /tmp/fakewsl/pwned)")
run(cfg2)
args = last("args")
assert args[args.index("--model") + 1] == cfg2["model"] and not os.path.exists("/tmp/fakewsl/pwned")
assert recast.normalize_model("opus5.5") == "claude-opus-5-5" and recast.normalize_model(" Opus ") == "opus"
assert recast.normalize_model("Sonnet 5") == "claude-sonnet-5" and recast.normalize_model("claude-opus-5-5") == "claude-opus-5-5"
assert recast.normalize_model("my-custom[1m]") == "my-custom[1m]"
print("quoting ok")

big = "long draft line with 中文 and symbols <>&|;\n" * 6000
run(cfg, user=big)
assert last("in")["prompt"] == big
print("large draft ok (%d KB)" % (len(big.encode()) // 1024))

os.environ["FAKE_MODE"] = "final-only"
assert run(cfg) == ["Could you take a look at this?"]
os.environ["FAKE_MODE"] = "error"
try: run(cfg); raise AssertionError
except recast.SignInNeeded as e:
    assert "inside WSL" in str(e); print("error:", str(e).replace("\n", " | "))
os.environ["FAKE_MODE"] = "slow"
t = time.time(); flag = {"v": False}
threading.Timer(0.5, lambda: flag.update(v=True)).start()
assert run(cfg, stop=lambda: flag["v"]) == [] and time.time() - t < 3
print("cancel took %.1fs" % (time.time() - t))
os.environ["FAKE_MODE"] = "stream"

os.environ["HOME"] = "/tmp/nohome"
recast.WSL_COMMAND = ["bash", "--noprofile", "-s"]   # the sandbox's own profile would add a real claude
try: run(cfg); raise AssertionError
except recast.RecastError as e:
    assert "Windows or inside WSL" in str(e); print("missing:", e)
try: run(dict(cfg, claude_code_location="windows")); raise AssertionError
except recast.RecastError as e:
    assert "not found on Windows" in str(e); print("windows only:", e)
os.environ["HOME"] = "/tmp/wslhome"

# ---- 2. picking a distribution, through a stand-in wsl.exe -------------------
os.environ["PATH"] = "/tmp/fakewsl:/usr/bin:/bin"
recast.WSL_COMMAND = ["wsl.exe", "-e", "bash", "-l", "-s"]
calls = lambda: open("/tmp/fakewsl/calls").read().split()
def reset():
    open("/tmp/fakewsl/calls", "w").close(); recast._wsl_distro_found.clear()

for utf8 in ("", "1"):
    os.environ["FAKE_WSL_UTF8"] = utf8
    assert recast.wsl_distros() == ["Ubuntu-Empty", "Ubuntu"], recast.wsl_distros()
reset()
assert run(cfg) == ["Could you ", "take a look ", "at this?"]
assert calls() == ["Ubuntu-Empty", "Ubuntu"], calls()          # skipped Docker's, fell through the empty one
assert run(cfg) and calls() == ["Ubuntu-Empty", "Ubuntu", "Ubuntu"]   # remembered
print("distribution choice ok:", calls())
reset()
assert run(dict(cfg, wsl_distro="Ubuntu")) and calls() == ["Ubuntu"]
assert run(dict(cfg, claude_code_location="wsl")) and calls()[-1] == "Ubuntu"
reset()
try: run(dict(cfg, wsl_distro="Ubuntu-Empty")); raise AssertionError
except recast.RecastError as e: assert "Ubuntu-Empty" in str(e); print("picked, empty:", e)
try: run(dict(cfg, wsl_distro="Broken")); raise AssertionError
except recast.RecastError as e: assert "0x80070003" in str(e); print("picked, broken:", e)

left = set(glob.glob("/tmp/tmp.*")) - before
assert not left, f"temp folders left behind: {left}"
kept = os.listdir(f"/tmp/recast-{os.getuid()}")
assert len(kept) <= 3 and all(n.startswith("system-") and n.endswith(".txt") for n in kept), kept
print("files kept inside the stand-in WSL:", len(kept))
assert not [f for f in os.listdir("/tmp") if f.startswith("tmp") and f.endswith(".txt")]

# The folder for the instructions is in /tmp, which every user of that Linux
# shares. A link or a folder that someone else put there first is refused.
import shutil
SHARED, VICTIM = "/tmp/fakewsl/tmp", "/tmp/fakewsl/victim"
mine = f"{SHARED}/recast-{os.getuid()}"
def shared_tmp():
    shutil.rmtree(SHARED, ignore_errors=True); shutil.rmtree(VICTIM, ignore_errors=True)
    os.makedirs(SHARED); os.makedirs(VICTIM); os.chmod(VICTIM, 0o755)
recast.WSL_COMMAND, os.environ["TMPDIR"] = ["bash", "-s"], SHARED
shared_tmp()
assert run(cfg) and os.stat(mine).st_mode & 0o777 == 0o700 and os.listdir(mine)
shared_tmp(); os.symlink(VICTIM, mine)
try: run(cfg); raise AssertionError("a link was followed")
except recast.RecastError as e: assert "could not use its folder" in str(e), e
assert not os.listdir(VICTIM) and os.stat(VICTIM).st_mode & 0o777 == 0o755
if os.getuid() == 0:        # only root can hand a folder to another user
    shared_tmp(); os.makedirs(mine); os.chown(mine, 65534, 65534); os.chmod(mine, 0o777)
    try: run(cfg); raise AssertionError("someone else's folder was used")
    except recast.RecastError as e: assert "could not use its folder" in str(e), e
    assert not os.listdir(mine)
del os.environ["TMPDIR"]
recast.WSL_COMMAND = ["wsl.exe", "-e", "bash", "-l", "-s"]
print("shared /tmp: own folder used, a planted link or folder refused")

# ---- 3. account and sign-in inside the stand-in WSL ----------------------------
AUTH = "/tmp/wslhome/.fake_claude_auth.json"
def signed(flag): json.dump({"loggedIn": flag, "email": "tester@example.com", "subscriptionType": "pro"}, open(AUTH, "w"))
signed(True); reset()
b = recast.make_backend(cfg)
info = b.account()
assert info["state"] == "signed_in" and info["where"] == "WSL (Ubuntu)" and info["plan"] == "pro", info
assert calls() == ["Ubuntu-Empty", "Ubuntu"] and recast._wsl_distro_found == ["Ubuntu"]
signed(False)
assert b.account()["state"] == "signed_out"
try: run(cfg); raise AssertionError
except recast.SignInNeeded as e: print("signed out:", str(e).replace("\n", " | "))
reset()                                   # sign-in has to find the right distribution by itself
assert b.sign_in() == 0 and calls()[-1] == "Ubuntu", calls()
assert json.load(open("/tmp/fakecc/last_login.json")) == ["auth", "login", "--claudeai"]
assert b.account()["state"] == "signed_in" and run(cfg)
assert recast.make_backend(dict(cfg, wsl_distro="Ubuntu-Empty")).account()["state"] == "missing"
assert "0x80070003" in recast.make_backend(dict(cfg, wsl_distro="Broken")).account()["detail"]
print("account in wsl ok:", b.account())
print("wsl route ok")

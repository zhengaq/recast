"""The updater without a window: what it accepts, refuses, downloads and swaps.

    python3 test_update.py <recast folder> <scratch folder>

Starts fake_github.py on a free port and points Recast at it through
RECAST_UPDATE_TEST_PORT.
"""
import atexit
import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

SOURCE, SCRATCH = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
shutil.rmtree(SCRATCH, ignore_errors=True)
INSTALL, APPDATA = SCRATCH / "install", SCRATCH / "appdata"
SHIPPED = ("recast.py", "Start Recast.bat", "Stop Recast.bat", "README.md")
INSTALL.mkdir(parents=True)
for name in SHIPPED:
    shutil.copy2(SOURCE / name, INSTALL / name)
os.environ["APPDATA"] = str(APPDATA)
sys.path.insert(0, str(SOURCE / "tools"))
sys.path.insert(0, str(INSTALL))
import release as release_tool  # noqa: E402
import recast  # noqa: E402

NOW = recast.VERSION
passed = []


def check(name, condition, detail=""):
    if not condition:
        print(f"FAIL {name} {detail}")
        sys.exit(1)
    passed.append(name)
    print(f"ok   {name}")


def free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def make_release(folder: Path, version: int, notes="Faster start.", edit=None):
    """A release folder holding this Recast with another version number."""
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    for name in SHIPPED:
        shutil.copy2(SOURCE / name, folder / name)
    text = (folder / "recast.py").read_text(encoding="utf-8")
    assert f"VERSION = {NOW} " in text
    text = text.replace(f"VERSION = {NOW} ", f"VERSION = {version} ", 1)
    if edit:
        text = edit(text)
    (folder / "recast.py").write_text(text, encoding="utf-8", newline="")
    (folder / "README.md").write_bytes((SOURCE / "README.md").read_bytes() + b"\nNew in this one.\n")
    described = release_tool.describe(folder, notes)
    described["version"] = version       # also when the edit broke the VERSION line
    (folder / "release.json").write_text(json.dumps(described), encoding="utf-8")
    return folder


def serve(folder: Path, log=None):
    port = free_port()
    args = [sys.executable, str(SOURCE / "tests" / "fake_github.py"), str(port), str(folder)]
    proc = subprocess.Popen(args + ([str(log)] if log else []), stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    atexit.register(proc.kill)
    for _ in range(50):
        try:
            socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
            break
        except OSError:
            time.sleep(0.1)
    os.environ["RECAST_UPDATE_TEST_PORT"] = str(port)
    return proc


def run_check(download=True, token="good-token", retry_bad=False, state=None):
    """One whole check, on this thread. Returns (what, found, updater)."""
    news = []
    updater = recast.Updater(lambda what, found: news.append((what, found)))
    if state is not None:
        updater.state = state
    updater._run(token, download, retry_bad)
    return news[-1][0], news[-1][1], updater


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ---- release.json ---------------------------------------------------------
good = {"version": 10, "notes": "  A\nnote  ", "files": {"recast.py": {"sha256": "a" * 64, "size": 5}}}
check("manifest: a good one is read", recast.read_manifest(json.dumps(good).encode())
      == {"version": 10, "notes": "A note", "files": good["files"]})
for label, change in {
    "no recast.py": lambda m: m.update(files={"README.md": {"sha256": "a" * 64, "size": 5}}),
    "version as text": lambda m: m.update(version="10"),
    "version true": lambda m: m.update(version=True),
    "version zero": lambda m: m.update(version=0),
    "path with folder": lambda m: m["files"].update({"sub/x.py": {"sha256": "a" * 64, "size": 5}}),
    "path going up": lambda m: m["files"].update({"..\\x.py": {"sha256": "a" * 64, "size": 5}}),
    "hidden name": lambda m: m["files"].update({".x.py": {"sha256": "a" * 64, "size": 5}}),
    "an exe": lambda m: m["files"].update({"x.exe": {"sha256": "a" * 64, "size": 5}}),
    "a device name": lambda m: m["files"].update({"con.txt": {"sha256": "a" * 64, "size": 5}}),
    "a device name and a space": lambda m: m["files"].update({"con .py": {"sha256": "a" * 64, "size": 5}}),
    "a space before the dot": lambda m: m["files"].update({"notes .txt": {"sha256": "a" * 64, "size": 5}}),
    "short checksum": lambda m: m["files"].update({"recast.py": {"sha256": "abc", "size": 5}}),
    "upper case checksum": lambda m: m["files"].update({"recast.py": {"sha256": "A" * 64, "size": 5}}),
    "huge file": lambda m: m["files"].update({"recast.py": {"sha256": "a" * 64, "size": 10 ** 9}}),
    "size as text": lambda m: m["files"].update({"recast.py": {"sha256": "a" * 64, "size": "5"}}),
    "files as list": lambda m: m.update(files=["recast.py"]),
    "too many files": lambda m: m["files"].update({f"f{i}.txt": {"sha256": "a" * 64, "size": 5}
                                                   for i in range(12)}),
}.items():
    broken = json.loads(json.dumps(good))
    change(broken)
    try:
        recast.read_manifest(json.dumps(broken).encode())
        check(f"manifest: refuses {label}", False)
    except recast.UpdateError:
        check(f"manifest: refuses {label}", True)
for raw in (b"", b"not json", b"[1,2]", b'"text"', b"\xff\xfe"):
    try:
        recast.read_manifest(raw)
        check(f"manifest: refuses {raw!r}", False)
    except recast.UpdateError:
        check(f"manifest: refuses {raw!r}", True)

# ---- nothing newer --------------------------------------------------------
same = make_release(SCRATCH / "release-same", NOW)
log = SCRATCH / "requests.log"
server = serve(same, log)
what, found, _ = run_check()
check("same version: nothing to do", what == "current" and found["version"] == NOW, what)
requests = [json.loads(line) for line in log.read_text().splitlines()]
check("same version: two requests, nothing downloaded", len(requests) == 2, str(len(requests)))
sent = {key.lower(): value for key, value in requests[0]["headers"].items()}
check("request: carries the token, a plain user agent and nothing else of note",
      sent.get("authorization") == "Bearer good-token" and sent.get("user-agent") == "Recast-updater"
      and set(sent) <= {"authorization", "user-agent", "accept", "x-github-api-version", "host",
                        "connection", "accept-encoding"}, str(sent))
check("state: the check is remembered", recast.load_update_state().get("result") == "current")

# No token is needed: the repository is public.
log.unlink()
what, found, _ = run_check(token="")
requests = [json.loads(line) for line in log.read_text().splitlines()]
sent = {key.lower(): value for key, value in requests[0]["headers"].items()}
check("no token: the check works", what == "current" and found["version"] == NOW, f"{what} {found}")
check("no token: no authorization is sent, and nothing else of note",
      len(requests) == 2 and "authorization" not in sent and sent.get("user-agent") == "Recast-updater"
      and set(sent) <= {"user-agent", "accept", "x-github-api-version", "host", "connection",
                        "accept-encoding"}, str(sent))
check("no token: nothing is said about a refused token",
      not found.get("token_refused") and recast.load_update_state().get("token_refused") is False)
server.kill()

older = make_release(SCRATCH / "release-older", NOW - 1)
server = serve(older)
what, found, _ = run_check()
check("older version on GitHub: never goes back", what == "current", what)
check("older version: nothing staged", not (INSTALL / "updates" / "new" / "recast.py").exists())
server.kill()

# ---- a newer one ----------------------------------------------------------
newer = make_release(SCRATCH / "release-newer", NOW + 1)
server = serve(newer)
what, found, _ = run_check(download=False)
check("ask mode: a newer version is seen but not downloaded",
      what == "available" and found["version"] == NOW + 1 and found["notes"] == "Faster start."
      and not (INSTALL / "updates" / "new" / "recast.py").exists(), what)

what, found, _ = run_check()
staged = INSTALL / "updates" / "new"
check("auto mode: downloaded, checked and ready", what == "ready", f"{what} {found}")
check("download: only the files that differ", sorted(found["names"]) == ["README.md", "recast.py"],
      str(found.get("names")))
check("download: bytes equal the release", all(sha(staged / n) == sha(newer / n) for n in found["names"]))
check("download: nothing replaced yet", sha(INSTALL / "recast.py") == sha(SOURCE / "recast.py"))
check("download: the start-up check left nothing behind",
      sorted(p.name for p in staged.iterdir()) == ["README.md", "recast.py"],
      str(sorted(p.name for p in staged.iterdir())))

for mode, kind, words in (("401", "token", "refused the update token"),
                          ("404", "token", "found nothing at zhengaq/recast"),
                          ("500", "", "error (500)"), ("ratelimit", "", "slow down")):
    (newer / "mode.txt").write_text(mode)
    what, found, _ = run_check()
    check(f"GitHub answers {mode}: said plainly, nothing staged",
          what == "error" and found["kind"] == kind and words in found["message"]
          and not (staged / "recast.py").exists(), f"{what} {found}")
(newer / "mode.txt").write_text("ok")

# A token GitHub no longer accepts is not needed to read a public repository:
# the check goes on without it, says so, and the token is not sent again.
newer_log = SCRATCH / "newer.log"
server.kill()
server = serve(newer, newer_log)
what, found, _ = run_check(token="wrong-token")
requests = [json.loads(line) for line in newer_log.read_text().splitlines()]
carried = ["Authorization" in request["headers"] for request in requests]
check("wrong token: the update still arrives, without the token",
      what == "ready" and found.get("token_refused") is True
      and recast.load_update_state().get("token_refused") is True, f"{what} {found}")
check("wrong token: sent once, then never again", carried[0] and not any(carried[1:]), str(carried))
what, found, _ = run_check(token="")
check("no token: downloaded, checked and ready", what == "ready" and not found.get("token_refused"),
      f"{what} {found}")

# While the repository cannot be read without a token, a wrong token is the
# thing to report, and no token at all is not called a token problem.
(newer / "mode.txt").write_text("private")
what, found, _ = run_check(token="wrong-token")
check("private, wrong token: refused, and the token is named",
      what == "error" and found["kind"] == "token" and "refused the update token" in found["message"],
      f"{what} {found}")
what, found, _ = run_check(token="")
check("private, no token: said plainly, not blamed on a token",
      what == "error" and found["kind"] == "" and "nothing to read" in found["message"]
      and not (staged / "recast.py").exists(), f"{what} {found}")
what, found, _ = run_check()
check("private, good token: works", what == "ready", f"{what} {found}")
(newer / "mode.txt").write_text("ratelimit")
what, found, _ = run_check(token="")
check("rate limit, no token: says why", what == "error" and "few checks an hour" in found["message"],
      f"{what} {found}")
(newer / "mode.txt").write_text("ok")

# A redirect to another host must not be followed: the token would go with it.
other_log = SCRATCH / "other.log"
real_port = os.environ["RECAST_UPDATE_TEST_PORT"]
other = serve(newer, other_log)
other_port = os.environ["RECAST_UPDATE_TEST_PORT"]
os.environ["RECAST_UPDATE_TEST_PORT"] = real_port
(newer / "mode.txt").write_text(f"elsewhere:{other_port}")
what, found, _ = run_check()
check("redirect to another host: not followed", what == "error" and "unexpected" in found["message"],
      f"{what} {found}")
check("redirect to another host: the token never went there", not other_log.exists())
other.kill()

(newer / "mode.txt").write_text("corrupt")
what, found, _ = run_check()
check("a changed byte: the checksum catches it", what == "error" and "checksum" in found["message"],
      f"{what} {found}")
check("a changed byte: recast.py was not staged", not (staged / "recast.py").exists())
(newer / "mode.txt").write_text("ok")
server.kill()

what, found, _ = run_check()
check("GitHub unreachable: said plainly", what == "error" and "could not be reached" in found["message"],
      f"{what} {found}")

# ---- a release that this Python cannot load -------------------------------
broken = make_release(SCRATCH / "release-broken", NOW + 1, edit=lambda text: text + "\ndef oops(:\n")
server = serve(broken)
what, found, updater = run_check()
check("broken release: stopped by the start-up check", what == "error" and found["kind"] == "bad"
      and "start-up check" in found["message"], f"{what} {found}")
check("broken release: remembered as bad", updater.state.get("bad") == [NOW + 1])
check("broken release: logged", "failed its start-up check" in (APPDATA / "Recast" / "error.log").read_text())
what, found, updater = run_check()
check("broken release: not downloaded again by itself", what == "bad", what)
what, found, updater = run_check(retry_bad=True)
check("broken release: Try again really tries", what == "error" and found["kind"] == "bad", what)
server.kill()

liar = make_release(SCRATCH / "release-liar", NOW + 2,
                    edit=lambda text: text.replace(f"VERSION = {NOW + 2} ", f"VERSION = {NOW} ", 1))
server = serve(liar)
what, found, _ = run_check(state={})
check("release that names a new version but holds the same program: refused",
      what == "error" and "same program" in found["message"], f"{what} {found}")
server.kill()
liar = make_release(SCRATCH / "release-liar", NOW + 2, edit=lambda text: text.replace(
    f"VERSION = {NOW + 2} ", f"VERSION = {NOW} ", 1) + "\n# changed\n")
server = serve(liar)
what, found, _ = run_check(state={})
check("release whose program reports another version: refused", what == "error" and found["kind"] == "bad",
      f"{what} {found}")
server.kill()

# ---- putting files in place, and back -------------------------------------
server = serve(newer)
what, found, _ = run_check(state={})
check("ready again", what == "ready", what)
before = {name: sha(INSTALL / name) for name in SHIPPED}
recast.swap_files(found["names"])
check("swap: the new files are in place", all(sha(INSTALL / n) == sha(newer / n) for n in found["names"]))
check("swap: untouched files stay", sha(INSTALL / "Start Recast.bat") == before["Start Recast.bat"])
previous = INSTALL / "updates" / "previous"
check("swap: the replaced files are kept", all(sha(previous / n) == before[n] for n in found["names"])
      and json.loads((previous / "files.json").read_text())["version"] == NOW)
done = subprocess.run([sys.executable, str(INSTALL / "recast.py"), "--version"], capture_output=True, text=True)
check("swap: the installed program is the new version", done.stdout.strip() == f"Recast {NOW + 1}", done.stdout)
check("restore: reports success", recast.restore_previous() is True)
check("restore: the old files are back", all(sha(INSTALL / n) == before[n] for n in SHIPPED))

what, found, _ = run_check(state={})
real_replace, calls = os.replace, []


def failing_replace(source, target):
    calls.append(target)
    if len(calls) == 2:
        raise PermissionError(13, "Access is denied")
    return real_replace(source, target)


os.replace = failing_replace
try:
    recast.swap_files(found["names"])
    check("swap that fails half way: reported", False)
except recast.UpdateError as exc:
    check("swap that fails half way: reported", "could not be written" in str(exc), str(exc))
os.replace = real_replace
check("swap that fails half way: every file is the old one again",
      all(sha(INSTALL / n) == before[n] for n in SHIPPED))
server.kill()

print(f"\n{len(passed)} checks passed")

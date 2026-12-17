"""A whole update with real processes: Recast finds a newer version on the
stand-in GitHub, installs it once its window is closed, and the old version
starts the new one and watches it come up (or puts itself back).

    python3 update_e2e.py <recast folder> <scratch folder> good|crash|hang|ask|fresh [shots folder]

"fresh" is a PC where nothing was ever set: no token and no choice about
updates. It must look by itself, tell, and install nothing without a click.

Needs a display with a window manager (Xvfb + openbox) and xdotool. Under
Wine, set RECAST_PYTHON to the Windows python.exe launcher and run this
script with a Linux Python: see update_wine.sh.
"""
import atexit
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

SOURCE, SCRATCH, SCENARIO = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3]
SHOTS = Path(sys.argv[4]).resolve() if len(sys.argv) > 4 else None
PYTHON = os.environ.get("RECAST_PYTHON", "").split() or [sys.executable]
WINE = bool(os.environ.get("RECAST_PYTHON"))
SHIPPED = ("recast.py", "Start Recast.bat", "Stop Recast.bat", "README.md")
sys.path.insert(0, str(SOURCE / "tools"))
import release as release_tool  # noqa: E402

shutil.rmtree(SCRATCH, ignore_errors=True)
INSTALL, APPDATA, RELEASE = SCRATCH / "install", SCRATCH / "appdata", SCRATCH / "release"
DATA = APPDATA / "Recast"
for folder in (INSTALL, DATA, RELEASE):
    folder.mkdir(parents=True)
for name in SHIPPED:
    shutil.copy2(SOURCE / name, INSTALL / name)
    shutil.copy2(SOURCE / name, RELEASE / name)
NOW = release_tool.version_of(INSTALL)
NEXT = NOW + 1
START = "def run(after_update: int = 0, update_failed: int = 0):\n"
SAY = "            started_note_path().write_text("
EDITS = {
    "good": lambda text: text,
    "ask": lambda text: text,
    "fresh": lambda text: text,
    # Loads fine, so it passes the start-up check, then fails as it starts.
    "crash": lambda text: text.replace(START, START + '    raise RuntimeError("this version cannot start")\n', 1),
    # Comes up but never says so.
    "hang": lambda text: text.replace(SAY, "            (data_dir() / 'elsewhere.json').write_text(", 1),
}
text = (RELEASE / "recast.py").read_text(encoding="utf-8")
changed = EDITS[SCENARIO](text.replace(f"VERSION = {NOW} ", f"VERSION = {NEXT} ", 1))
assert changed != text and (SCENARIO in ("good", "ask", "fresh") or changed.count("\n") != text.count("\n")
                            or "elsewhere.json" in changed)
(RELEASE / "recast.py").write_text(changed, encoding="utf-8", newline="")
(RELEASE / "release.json").write_text(json.dumps(
    release_tool.describe(RELEASE, "Updates now install themselves.")), encoding="utf-8")
settings = {"config_version": 2, "tray_hint_shown": True,
            "borderless": WINE}       # on plain X only a framed window is given the keyboard
if SCENARIO != "fresh":
    settings.update(update_token="good-token", updates="ask" if SCENARIO == "ask" else "auto")
(DATA / "config.json").write_text(json.dumps(settings), encoding="utf-8")

with socket.socket() as probe:
    probe.bind(("127.0.0.1", 0))
    PORT = probe.getsockname()[1]
LOG = SCRATCH / "requests.log"
server = subprocess.Popen([sys.executable, str(SOURCE / "tests" / "fake_github.py"), str(PORT),
                           str(RELEASE), str(LOG)], stdin=subprocess.DEVNULL,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
atexit.register(server.kill)
time.sleep(0.5)

env = dict(os.environ, RECAST_UPDATE_TEST_PORT=str(PORT))
if WINE:
    wine_path = lambda p: subprocess.run(["winepath", "-w", str(p)], capture_output=True,  # noqa: E731
                                         text=True).stdout.strip()
    # Wine sets APPDATA itself, so a small starter sets it inside Python; the
    # copies Recast starts afterwards inherit it.
    launch = PYTHON + [wine_path(SOURCE / "tests" / "win_update_start.py"), wine_path(INSTALL),
                       wine_path(APPDATA)]
else:
    env["APPDATA"] = str(APPDATA)
    launch = PYTHON + [str(INSTALL / "recast.py")]
passed = []


def stop_all():
    subprocess.run(["pkill", "-9", "-f", "install.recast.py"], capture_output=True)


atexit.register(stop_all)


def shot(name):
    if SHOTS:
        SHOTS.mkdir(parents=True, exist_ok=True)
        subprocess.run(["import", "-window", "root", str(SHOTS / f"{SCENARIO}-{name}.png")],
                       capture_output=True)


def check(name, condition, detail=""):
    if not condition:
        shot("FAILED")
        print(f"FAIL {name} {detail}")
        print("processes:", running())
        print("first process said:", b"".join(said[-40:]).decode("utf-8", "replace"))
        print("windows:", subprocess.run("xdotool search --name Recast | while read w; do echo $w "
                                         "$(xdotool getwindowname $w) $(xdotool getwindowgeometry $w | tr '\\n' ' '); "
                                         "done", shell=True, capture_output=True, text=True).stdout)
        for extra in ("error.log", "update.json"):
            if (DATA / extra).exists():
                print(f"--- {extra}\n{(DATA / extra).read_text(errors='replace')[-1500:]}")
        sys.exit(1)
    passed.append(name)
    print(f"ok   {name}", flush=True)


def installed() -> int:
    return int(re.search(r"^VERSION = (\d+)", (INSTALL / "recast.py").read_text(encoding="utf-8"), re.M).group(1))


def state() -> dict:
    try:
        return json.loads((DATA / "update.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def running() -> list:
    """Command lines of the Recast processes that are alive."""
    out = subprocess.run(["pgrep", "-af", "install.recast.py"], capture_output=True, text=True).stdout
    return [line for line in out.splitlines() if "pgrep" not in line]


def wait(what, condition, seconds):
    end = time.time() + seconds
    while time.time() < end:
        if condition():
            return True
        time.sleep(0.5)
    check(what, False, f"(waited {seconds}s)")


first = subprocess.Popen(launch, env=env, stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
said = []          # whatever the first process prints (a Wine crash report, a traceback)
threading.Thread(target=lambda: said.extend(iter(first.stdout.readline, b"")), daemon=True).start()
time.sleep(6 if WINE else 3)
shot("1-started")
check("the installed version starts", first.poll() is None and installed() == NOW)


def window_open() -> bool:
    found = subprocess.run(["xdotool", "search", "--onlyvisible", "--name", "^Recast$"],
                           capture_output=True, text=True).stdout.split()
    return bool(found)


def close_window():
    """Click the x: closing the window leaves Recast running. (Not the Esc key:
    a key sent by xdotool can arrive again at the next window that opens.)"""
    for _ in range(10):
        if not window_open():
            return True
        if WINE:        # the popup has the keyboard there, and after an update it stays closed
            subprocess.run(["xdotool", "key", "Escape"])
        else:
            subprocess.run("xdotool search --onlyvisible --name '^Recast$' mousemove --window %1 628 28 "
                           "click 1", shell=True, capture_output=True, timeout=20)    # the x in the header
        time.sleep(1)
    return False


wait("its window opens", window_open, 30)
check("closing the window leaves it running", close_window() and first.poll() is None)
closed_at = time.time()

if SCENARIO in ("ask", "fresh"):
    wait("the newer version is noticed", lambda: state().get("result") == "available", 40)
    time.sleep(40)
    check("ask mode: nothing is downloaded or installed without a click",
          installed() == NOW and not (INSTALL / "updates" / "new" / "recast.py").exists()
          and state().get("version") == NEXT and first.poll() is None)
    asked = [json.loads(line)["path"] for line in LOG.read_text().splitlines()]
    check("ask mode: only the release description was fetched",
          all("commits/main" in path or "release.json" in path for path in asked), str(asked))
    if SCENARIO == "fresh":
        sent = [json.loads(line)["headers"] for line in LOG.read_text().splitlines()]
        check("a fresh PC: asked without any token", sent and not any("Authorization" in h for h in sent))
    print(f"\n{len(passed)} checks passed ({SCENARIO})")
    sys.exit(0)

wait("the newer version is downloaded and checked",
     lambda: (INSTALL / "updates" / "new" / "recast.py").exists() or installed() == NEXT, 40)
check("nothing is replaced while the window was only just closed",
      time.time() - closed_at > 20 or installed() == NOW)
# (A version that fails at once is swapped in and out again within a second.)
wait("the files are swapped once Recast has been idle",
     lambda: installed() == NEXT or NEXT in (state().get("bad") or []), 75)
check("the replaced files are kept", (INSTALL / "updates" / "previous" / "recast.py").exists())

if SCENARIO == "good":
    wait("the new version says it is up", lambda: (DATA / "update-ok.json").exists(), 30)
    wait("the old process ends by itself", lambda: first.poll() is not None, 15)
    time.sleep(2)
    shot("2-updated")
    if WINE:
        check("with a tray icon to speak from, the new version stays out of the way", not window_open())
    else:               # with no tray, the new version opens its window to say so
        check("the new version shows itself", window_open())
    lines = running()
    check("exactly one Recast is running, started by the update",
          len([l for l in lines if "--after-update" in l]) >= 1
          and not [l for l in lines if "--after-update" not in l], str(lines))
    check("it is the new version", json.loads((DATA / "update-ok.json").read_text())["version"] == NEXT
          and installed() == NEXT)
    now = state()
    check("the state says current, with nothing left over",
          now.get("result") == "current" and "installing" not in now and not now.get("bad"), str(now))
    check("no error was logged", not (DATA / "error.log").exists(),
          (DATA / "error.log").read_text() if (DATA / "error.log").exists() else "")
    time.sleep(35)
    check("the new version keeps running and does not update again",
          len(running()) >= 1 and installed() == NEXT and state().get("result") == "current")
else:
    limit = 30 if SCENARIO == "crash" else 100
    wait("the old files are put back", lambda: installed() == NOW, limit)
    wait("the old version is started again", lambda: any("--update-failed" in l for l in running()), 20)
    wait("the process that did the watching ends", lambda: first.poll() is not None, 15)
    time.sleep(4)
    shot("2-undone")
    if WINE:
        check("the restored version stays out of the way too", not window_open())
    lines = running()
    check("only the old version is running", lines and all("--update-failed" in l for l in lines), str(lines))
    check("every file is the old one again",
          all((INSTALL / n).read_bytes() == (SOURCE / n).read_bytes() for n in SHIPPED))
    check("the failed version is remembered", state().get("bad") == [NEXT], str(state()))
    check("what happened is logged", "did not come up" in (DATA / "error.log").read_text())
    time.sleep(45)
    after = state()
    check("the failed version is not installed again by itself",
          installed() == NOW and after.get("result") == "bad" and len(running()) >= 1
          and not (INSTALL / "updates" / "new" / "recast.py").exists(), str(after))

print(f"\n{len(passed)} checks passed ({SCENARIO})")

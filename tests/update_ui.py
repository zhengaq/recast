"""The update rows in Settings, driven in a real window under Xvfb, against
the stand-in GitHub. Ends with a real install started from "Install now".

    python3 update_ui.py <recast folder> <scratch folder> <shots folder> [light|dark]
"""
import atexit
import json
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

SOURCE, SCRATCH, SHOTS = (Path(arg).resolve() for arg in sys.argv[1:4])
THEME = sys.argv[4] if len(sys.argv) > 4 else "light"
SHIPPED = ("recast.py", "Start Recast.bat", "Stop Recast.bat", "README.md")
shutil.rmtree(SCRATCH, ignore_errors=True)
INSTALL, APPDATA, RELEASE = SCRATCH / "install", SCRATCH / "appdata", SCRATCH / "release"
for folder in (INSTALL, APPDATA, RELEASE, SHOTS):
    folder.mkdir(parents=True, exist_ok=True)
for name in SHIPPED:
    shutil.copy2(SOURCE / name, INSTALL / name)
os.environ["APPDATA"] = str(APPDATA)
sys.path.insert(0, str(SOURCE / "tools"))
sys.path.insert(0, str(INSTALL))
import release as release_tool  # noqa: E402
import recast  # noqa: E402

NOW = recast.VERSION
NOTES = "Voice input starts faster, and the history can be searched."


def offer(version: int):
    """Make the stand-in GitHub offer this version."""
    for name in SHIPPED:
        shutil.copy2(SOURCE / name, RELEASE / name)
    text = (RELEASE / "recast.py").read_text(encoding="utf-8")
    (RELEASE / "recast.py").write_text(text.replace(f"VERSION = {NOW} ", f"VERSION = {version} ", 1),
                                       encoding="utf-8", newline="")
    (RELEASE / "release.json").write_text(json.dumps(release_tool.describe(RELEASE, NOTES)),
                                          encoding="utf-8")


offer(NOW)
with socket.socket() as probe:
    probe.bind(("127.0.0.1", 0))
    PORT = probe.getsockname()[1]
server = subprocess.Popen([sys.executable, str(SOURCE / "tests" / "fake_github.py"), str(PORT), str(RELEASE)],
                          stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
atexit.register(server.kill)
atexit.register(lambda: subprocess.run(["pkill", "-9", "-f", "install.recast.py --after-update"],
                                       capture_output=True))
os.environ["RECAST_UPDATE_TEST_PORT"] = str(PORT)
recast.save_config(dict(recast.DEFAULTS, theme=THEME, borderless=False, tray_hint_shown=True))


class Fake:
    name = "claude_code"

    def __init__(self, cfg):
        self.cfg = cfg

    def account(self):
        return {"state": "signed_in", "where": "Windows", "detail": "", "email": "avery@example.com",
                "plan": "max"}

    def stream(self, system, user, mode, cancelled):
        yield "ok"


class Bubbles:
    """Stands in for the tray icon and keeps what it was asked to say."""
    active = True
    said: list = []

    def start(self): pass
    def update(self): pass
    def stop(self): pass

    def notify(self, title, text):
        Bubbles.said.append((title, text))


recast.make_backend = lambda cfg: Fake(cfg)
recast.UPDATE_QUIET = 3600          # nothing installs itself behind the test's back
popup_ref = {}
real_popup = recast.Popup


class Spy(real_popup):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        popup_ref["p"] = self
        self.tray = Bubbles()
        self.root.after(800, run_steps)


recast.Popup = Spy
done = []


def shot(name):
    p = popup_ref["p"]
    p.root.update()
    time.sleep(0.15)
    p.root.update()
    subprocess.run(["import", "-window", "root", str(SHOTS / f"{THEME}-{name}.png")], check=True)


def run_steps():
    p = popup_ref["p"]
    root = p.root

    def die(exc_type, exc, trace):
        import traceback
        traceback.print_exception(exc_type, exc, trace)
        os._exit(1)

    root.report_callback_exception = die

    def settled(then, tries=100):
        """Call then() once the updater has finished and its news was handled."""
        if p.updater.working or not p.events.empty() or p.update_note:
            assert tries, "the updater never finished"
            root.after(100, lambda: settled(then, tries - 1))
        else:
            root.after(50, then)

    def step1():
        # A fresh PC: updates ask first, need no token, and nothing was checked yet.
        root.update()
        p.open_settings(); root.update()
        assert p.settings_on == "main" and p.page_button.cget("text") == "Updates"
        assert f"Version {NOW}, running as" in p.process_var.get(), p.process_var.get()
        assert not p.update_page.winfo_ismapped() and p.settings_page.winfo_ismapped()
        shot("u0-settings-main")
        p.page_button.invoke(); root.update()
        assert p.settings_on == "updates" and p.page_button.cget("text") == "All settings"
        assert p.update_page.winfo_ismapped() and not p.settings_page.winfo_ismapped()
        assert p.update_var.get() == f"This is version {NOW}. Not checked yet.", p.update_var.get()
        assert p.update_button.cget("text") == "Check now"
        assert p.set_vars["updates"].get() == "ask" and p.set_vars["update_token"].get() == ""
        assert not p.update_checked, "the first look comes ten seconds after start-up"
        shot("u1-not-checked-yet")
        # Check now works with no token at all.
        p.update_button.invoke(); root.update()
        assert p.updater.working and p.set_message.get() == "", p.set_message.get()
        settled(step1b)

    def step1b():
        assert f"This is version {NOW}, the latest. Checked" in p.update_var.get(), p.update_var.get()
        assert "token" not in p.update_var.get() and not Bubbles.said
        shot("u1b-checked-without-token")
        # A mistyped token: Save keeps Settings open and says what GitHub answered.
        # The repository is public, so the check itself still goes through.
        p.set_vars["update_token"].set("wrong-token")
        p.page_button.invoke(); root.update()      # back on the main page when Save is pressed
        p.save_settings(); root.update()
        said = p.set_message.get()          # GitHub's stand-in can answer before the next line runs
        assert p.in_settings and ("Asking GitHub" in said or "did not accept" in said), said
        assert p.settings_on == "updates", "the answer about the token shows on the updates page"
        settled(step2)

    def step2():
        assert p.in_settings and "did not accept the token" in p.set_message.get(), p.set_message.get()
        assert "Recast checks without it" in p.set_message.get(), p.set_message.get()
        assert f"version {NOW}, the latest" in p.update_var.get() \
            and "did not accept the update token" in p.update_var.get(), p.update_var.get()
        assert not Bubbles.said, "an answer shown in Settings needs no bubble"
        shot("u2-token-refused")
        # The right token, with nothing newer out.
        p.set_vars["update_token"].set("  good-token ")
        p.save_settings(); root.update()
        settled(step3)

    def step3():
        assert p.cfg["update_token"] == "good-token"
        assert f"The token works, and version {NOW} is the latest" in p.set_message.get(), p.set_message.get()
        assert f"This is version {NOW}, the latest. Checked" in p.update_var.get(), p.update_var.get()
        assert p.tray_state()["update"] == ""
        shot("u3-token-works")
        # A newer version comes out; this PC is set to ask first.
        offer(NOW + 1)
        p.set_vars["updates"].set("ask")
        p.save_settings(); root.update()
        assert not p.in_settings and p.cfg["updates"] == "ask"
        p.hide()
        p.updater.state["checked_at"] = 0           # as if hours had passed
        p._update_tick()
        settled(step4)

    def step4():
        assert p.update_available and p.update_available["version"] == NOW + 1 and not p.update_ready
        assert not (INSTALL / "updates" / "new" / "recast.py").exists(), "ask first: nothing fetched yet"
        assert Bubbles.said == [(f"Recast version {NOW + 1} is available",
                                 NOTES + "\nRight-click this icon to install it.")], Bubbles.said
        assert p.tray_state()["update"] == f"Install version {NOW + 1} and restart"
        p.updater.state["checked_at"] = 0
        p._update_tick()
        settled(step5)

    def step5():
        assert len(Bubbles.said) == 1, "the same version is announced once"
        p._on_tray("settings"); root.update()
        assert p.settings_on == "main" and p.page_button.cget("text") == "Update available"
        p.page_button.invoke(); root.update()
        assert f"Version {NOW + 1} is out: {NOTES}" in p.update_var.get(), p.update_var.get()
        assert p.update_button.cget("text") == "Install now"
        shot("u4-ask-first-available")
        # The token stops working later (expired). With a public repository the
        # check goes on without it, and no bubble is needed.
        p.toggle_settings()
        p.hide()
        p.cfg["update_token"] = "wrong-token"
        p.updater.state["checked_at"] = 0
        p._update_tick()
        settled(step5b)

    def step5b():
        assert len(Bubbles.said) == 1, Bubbles.said
        assert p.update_available and p.updater.state.get("token_refused") is True
        # Only where the repository cannot be read without one does a token that
        # stopped working stop the updates: one bubble, not one at every check.
        (RELEASE / "mode.txt").write_text("private")
        p.updater.state["checked_at"] = 0
        p._update_tick()
        settled(step6)

    def step6():
        assert len(Bubbles.said) == 2 and Bubbles.said[1][0] == "Recast cannot check for updates", Bubbles.said
        assert not p.update_available and p.tray_state()["update"] == ""
        p.updater.state["checked_at"] = 0
        p._update_tick()
        settled(step7)

    def step7():
        assert len(Bubbles.said) == 2, Bubbles.said
        (RELEASE / "mode.txt").write_text("ok")
        # Automatic, with the window open: it is downloaded and waits for the window to close.
        p.cfg["update_token"] = "good-token"
        p.cfg["updates"] = "auto"
        p._on_tray("settings"); root.update()
        p.page_button.invoke(); root.update()
        p.update_button.invoke()
        settled(step8)

    def step8():
        assert p.update_ready and p.update_ready["version"] == NOW + 1 and not p.handover
        assert "downloaded and checked" in p.update_var.get(), p.update_var.get()
        assert p.update_button.cget("text") == "Install now"
        assert (INSTALL / "updates" / "new" / "recast.py").exists()
        shot("u5-downloaded-waiting")
        p._update_tick(); root.update()
        assert not p.handover, "must not restart while the window is open"
        # Off: Recast stops looking by itself.
        p.cfg["updates"] = "off"
        ready, p.update_ready = p.update_ready, None
        p.updater.state["checked_at"] = 0
        p._update_tick(); root.update()
        assert not p.updater.working, "off: must not look"
        p.cfg["updates"] = "auto"
        p.update_ready = ready
        # Install now: the files are swapped and this copy lets go.
        done.append("steps")
        p.update_button.invoke()

    step1()


sys.argv = [str(INSTALL / "recast.py")]
started = time.time()
recast.main()        # returns once the old version has seen the new one come up
assert done == ["steps"], "the steps did not reach the install"
p = popup_ref["p"]
assert p.handover == NOW + 1
version_now = release_tool.version_of(INSTALL)
assert version_now == NOW + 1, version_now
note = json.loads((APPDATA / "Recast" / "update-ok.json").read_text())
assert note["version"] == NOW + 1, note
running = subprocess.run(["pgrep", "-af", "install.recast.py --after-update"], capture_output=True, text=True).stdout
assert f"--after-update {NOW}" in running, running
time.sleep(1.5)
subprocess.run(["import", "-window", "root", str(SHOTS / f"{THEME}-u6-after-update.png")], check=True)
state = json.loads((APPDATA / "Recast" / "update.json").read_text())
assert state.get("result") == "current" and "installing" not in state, state
assert not (APPDATA / "Recast" / "error.log").exists(), (APPDATA / "Recast" / "error.log").read_text()
print(f"update ui steps ok ({THEME}), handover took {time.time() - started:.0f}s in all")

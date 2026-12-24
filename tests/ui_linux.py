"""Drive the popup under Xvfb with a fake backend and take screenshots."""
import json, os
import subprocess
import sys
import time

sys.path.insert(0, sys.argv[1])
os.environ["APPDATA"] = sys.argv[2]
shots = sys.argv[3]
import recast  # noqa: E402
if len(sys.argv) > 4:
    recast.save_config(dict(recast.DEFAULTS, theme=sys.argv[4], borderless=False))

LIGHT = "Could you take a look at why the export button does nothing in Safari? It works fine in Chrome."
DEEP = ("I'm trying to get the export button working in Safari. It works in Chrome but does nothing in Safari, "
        "and I'd like to understand the cause rather than just patch it.")
NOTES = ("• \"take a look at\" stands for 帮我看看: the natural casual way to ask someone to investigate.\n"
         "• \"does nothing\" for 没反应: English describes the missing effect rather than a missing reaction.\n"
         "Worth adding: which Safari version you tested.")


class Fake:
    """Stands in for Claude Code: canned rewrites and a signed-in flag."""
    name = "claude_code"
    signed_in = False
    calls: list = []
    logins = 0

    def __init__(self, cfg):
        self.cfg = cfg

    def account(self):
        if not Fake.signed_in:
            return {"state": "signed_out", "where": "WSL (Ubuntu)", "detail": ""}
        return {"state": "signed_in", "where": "WSL (Ubuntu)", "detail": "",
                "email": "avery@example.com", "plan": "max"}

    def sign_in(self):
        time.sleep(0.6)
        Fake.logins += 1
        Fake.signed_in = True
        return 0

    def stream(self, system, user, mode, cancelled):
        Fake.calls.append((system, user, mode, self.cfg["model"]))
        if not Fake.signed_in:
            raise recast.SignInNeeded("Claude Code is not signed in inside WSL yet.\n\n"
                                      "Claude Code said: Not logged in · Please run /login")
        if "boom" in user:
            raise recast.RecastError("The API key was rejected. Check it in Settings.")
        text = NOTES if system == recast.PROMPT_EXPLAIN else (DEEP if mode == "deep" else LIGHT)
        for word in text.split(" "):
            if cancelled():
                return
            time.sleep(0.03)
            yield word + " "


recast.make_backend = lambda cfg: Fake(cfg)
steps = []
popup_ref = {}
real_popup = recast.Popup


class Spy(real_popup):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        popup_ref["p"] = self
        self.root.after(600, run_steps)


recast.Popup = Spy


def shot(name):
    p = popup_ref["p"]
    if p.busy:
        p.root.update_idletasks()   # update() would spin until the animation ends
    else:
        p.root.update()
        time.sleep(0.15)
        p.root.update()
    subprocess.run(["import", "-window", "root", os.path.join(shots, name + ".png")], check=True)


def run_steps():
    p = popup_ref["p"]
    root = p.root

    def die(exc_type, exc, trace):         # a failed step must stop the run, not hang it
        import traceback
        traceback.print_exception(exc_type, exc, trace)
        os._exit(1)

    root.report_callback_exception = die

    def step0():
        # First start, Claude Code not signed in: the welcome screen offers to sign in.
        root.update()
        assert p.visible and p.note_action == "sign_in", (p.note_action, p.account)
        assert p.note_button.winfo_ismapped() and "not signed in" in p._get(p.notes)
        shot("0-sign-in-needed")
        # A rewrite attempted while signed out gets the same offer, and resumes after sign-in.
        p.source.insert("1.0", "帮我看看为什么 export button 在 Safari 上没反应, Chrome 上是好的")
        p.source.event_generate("<Return>")
        root.after(300, step0b)

    def step0b():
        assert p.note_action == "sign_in" and "Not logged in" in p._get(p.notes), p._get(p.notes)
        p.note_button.invoke()
        root.update()
        assert p.signing_in and "window that just opened" in p._get(p.notes)
        shot("0b-signing-in")
        root.after(2800, step0c)

    def step0c():
        assert Fake.logins == 1 and not p.signing_in and p.account["state"] == "signed_in"
        assert not p.note_card.winfo_ismapped(), "the sign-in card should be gone"
        assert p._get(p.result) == LIGHT, "the rewrite should have resumed after sign-in"
        p._set(p.source, ""); p._set(p.result, ""); p.cache.clear()
        p.status.set("Signed in as avery@example.com")
        p.source.focus_force()
        step1()

    def step1():
        root.update()
        assert p.visible
        shot("1-welcome")
        p.source.insert("1.0", "帮我看看为什么 export button 在 Safari 上没反应, Chrome 上是好的")
        p.source.event_generate("<Return>")
        assert p.busy
        root.after(150, step1b)

    def step1b():
        shot("1b-streaming")
        root.after(1800, step2)

    def step2():
        assert p._get(p.result) == LIGHT, repr(p._get(p.result))
        assert p.status.get() == "Ready · copied", p.status.get()
        assert root.clipboard_get() == LIGHT, "the finished rewrite should be on the clipboard"
        assert not p.result_hint.winfo_ismapped()
        shot("2-light")
        # Model picker: one click switches the model and rewrites again with it.
        assert p.model_var.get() == "claude-opus-5-6" and Fake.calls[-1][3] == "claude-opus-5-6"
        assert [w.cget("text") for w in p.model_track.winfo_children()] == ["Sonnet", "Opus 5.5", "Opus 5.6"]
        older = [w for w in p.model_track.winfo_children() if w.cget("text") == "Opus 5.5"][0]
        older.invoke()
        assert p.cfg["model"] == "claude-opus-5-5" and recast.load_config()["model"] == "claude-opus-5-5" and p.busy
        root.after(1800, step2a)

    def step2a():
        assert Fake.calls[-1][3] == "claude-opus-5-5" and p._get(p.result) == LIGHT
        shot("2a-opus-5-5")
        sonnet = [w for w in p.model_track.winfo_children() if w.cget("text") == "Sonnet"][0]
        sonnet.invoke()
        assert p.cfg["model"] == "sonnet" and recast.load_config()["model"] == "sonnet" and p.busy
        root.after(1800, step2b)

    def step2b():
        assert Fake.calls[-1][3] == "sonnet" and p._get(p.result) == LIGHT
        shot("2b-sonnet")
        p.result.event_generate("<Tab>")
        root.after(2000, step3)

    def step3():
        assert p.mode.get() == "deep" and p._get(p.result) == DEEP, repr(p._get(p.result))
        p.explain()
        root.after(2500, step4)

    def step4():
        assert p._get(p.notes).strip() == NOTES, repr(p._get(p.notes))
        assert root.clipboard_get() == DEEP, "the notes must not replace the copied rewrite"
        shot("3-deep-notes")
        calls_before = len(Fake.calls)
        p.result.event_generate("<Tab>")   # back to light: served from cache
        root.update()
        assert p.mode.get() == "light" and p._get(p.result) == LIGHT
        assert len(Fake.calls) == calls_before, "cache miss"
        assert root.clipboard_get() == LIGHT and p.status.get() == "Ready · copied"   # the one on screen
        p._set(p.source, "boom")
        p.source.focus_force()
        root.update()
        p.source.event_generate("<Return>")
        root.after(600, step5)

    def step5():
        assert "rejected" in p._get(p.notes), p._get(p.notes)
        shot("4-error")
        p.open_settings()
        root.after(400, step6)

    def step6():
        assert p.in_settings
        assert "avery@example.com" in p.account_var.get() and "Max plan" in p.account_var.get(), p.account_var.get()
        assert p.account_button.cget("text") == "Switch account"
        assert p.set_vars["model"].get() == "sonnet" and not p.set_rows["model_other"][1].winfo_ismapped()
        shot("5-settings")
        p.account_button.invoke()                      # switch account from Settings
        root.update()
        assert p.signing_in and "window that just opened" in p.account_var.get()
        root.after(1500, step6b)

    def step6b():
        assert Fake.logins == 2 and not p.signing_in and "avery@example.com" in p.account_var.get()
        p.set_vars["model"].set("other")
        p._settings_model_changed()
        root.update()
        assert p.set_rows["model_other"][1].winfo_ismapped()
        p.save_settings()
        assert p.in_settings and "model name" in p.set_message.get()
        p.set_vars["model_other"].set("Opus 5")
        p.set_vars["effort"].set("high")
        shot("5b-settings-other-model")
        p.set_vars["backend"].set("api")
        p._settings_backend_changed()
        root.update()
        assert not p.set_rows["account"][1].winfo_ismapped()
        shot("6-settings-api")
        p.set_vars["backend"].set("claude_code")
        p._settings_backend_changed()
        p.set_vars["hotkey_deep"].set("ctrl+alt+space")
        p.save_settings()
        assert p.in_settings and "different" in p.set_message.get()
        p.set_vars["hotkey_deep"].set("ctrl+alt+d")      # now the voice hotkey
        p.save_settings()
        assert p.in_settings and "different" in p.set_message.get()
        p.set_vars["hotkey_deep"].set("ctrl+alt+r")
        p.set_vars["voice_model"].set("fast")
        p.save_settings()
        saved = recast.load_config()
        assert not p.in_settings and saved["hotkey_deep"] == "ctrl+alt+r"
        assert saved["voice_model"] == "fast" and saved["hotkey_voice"] == "ctrl+alt+d", saved
        assert saved["model"] == "claude-opus-5" and saved["effort"] == "high", saved
        assert [w.cget("text") for w in p.model_track.winfo_children()] == \
            ["Sonnet", "Opus 5.5", "Opus 5.6", "claude-opus-5"]
        root.update()
        shot("7-custom-model")
        root.event_generate("<Escape>")
        # Enter while still streaming inserts when ready
        p.open_with("hello", "light")
        assert p.busy
        p.insert()
        assert p.insert_when_done and "Will insert" in p.status.get()
        root.after(2500, step7)

    def step7():
        assert not p.visible, "popup should hide after insert"
        assert root.clipboard_get() == LIGHT, root.clipboard_get()
        # ---- voice: the one-time setup offer
        p.open_with("", "light")
        assert p.toggle_listening() == "break" and not p.listening
        assert p.note_action == "voice_setup" and "160 MB" in p.note_button.cget("text"), p.note_button.cget("text")
        shot("8-voice-setup-offer")
        # setup that fails, then one that works (stand-ins for the download)
        def failing(name, progress, cancelled):
            progress("Downloading the speech model (160 MB): 12%"); time.sleep(0.4)
            raise recast.RecastError("The speech model could not be downloaded. Check the internet connection and try again.")
        p.voice.setup = failing
        p.note_button.invoke()
        assert p.voice_setup_running
        root.after(250, step8)

    def step8():
        assert "12%" in p._get(p.notes), p._get(p.notes)
        shot("8b-voice-setting-up")
        root.after(600, step9)

    def step9():
        assert not p.voice_setup_running and p.note_action == "voice_setup"
        assert p.note_button.cget("text") == "Try again"
        p.voice.setup = lambda name, progress, cancelled: None
        p.note_button.invoke()
        root.after(300, step10)

    class Mic:
        level = 0.55
        def start(self): pass
        def stop(self): return b"\x01\x00" * 16000

    def step10():
        assert "Ready" in p._get(p.notes) and not p.voice_setup_running, p._get(p.notes)
        shot("8c-voice-ready")
        # ---- voice: listening, then the transcript is rewritten
        p.voice.ready = lambda name: True
        p.voice.load = lambda name: None
        p.voice.transcribe = lambda name, pcm: (time.sleep(0.3), "帮我看看为什么export button在Safari上没反应")[1]
        recast.make_recorder = Mic
        p._voice_hotkey()
        assert p.listening and p.source_hint.cget("text") == p.LISTEN_HINT
        root.after(700, step11)

    def step11():
        assert "Listening 0:00" in p.status.get(), p.status.get()
        shot("9-listening")
        p._escape()                       # Esc cancels the recording, the window stays
        assert not p.listening and p.visible and not p.transcribing
        p.toggle_listening()
        root.event_generate("<Return>")   # hmm: goes to the focused box
        root.after(100, step12)

    def step12():
        if p.listening:
            p.stop_listening()
        assert p.transcribing and p.status.get() == "Transcribing…", p.status.get()
        root.after(1200, step13)

    def step13():
        assert p.dictated and "Safari" in p._get(p.source), p._get(p.source)
        assert Fake.calls[-1][1].startswith("<note>") and "<draft>" in Fake.calls[-1][1]
        root.after(2500, step14)

    def step14():
        assert p._get(p.result).strip() == LIGHT, p._get(p.result)
        shot("9b-heard-and-rewritten")
        p.open_with("typed", "light")     # typed drafts carry no dictation note
        root.after(300, step15)

    def step15():
        assert Fake.calls[-1][1].startswith("<draft>"), Fake.calls[-1][1][:40]
        root.after(2500, step16)

    def step16():
        # ---- history: everything rewritten in this run is listed, newest first
        h = p.history
        assert os.path.exists(recast.history_path()), "no history file"
        on_disk = json.load(open(recast.history_path(), encoding="utf-8"))
        assert len(on_disk) == len(h.entries) >= 4, (len(on_disk), len(h.entries))
        assert h.entries[-1]["source"] == "typed" and h.entries[-1]["result"] == LIGHT
        spoken = [e for e in h.entries if e["dictated"]]
        assert spoken and "Safari" in spoken[-1]["source"]
        assert any(e["inserted"] for e in h.entries), "the inserted rewrite is not marked"
        h.entries[0]["at"] -= 20 * 3600          # one from yesterday evening, still inside 24 hours
        p.source.focus_set(); root.update()
        p.source.event_generate("<Control-h>")
        root.update()
        assert p.in_history and p._get(p.source) == "typed", "Ctrl+H ate a character"
        listed = p.history_list.get("1.0", "end")
        assert listed.index("typed") < listed.index("帮我看看") and "spoken" in listed and "inserted" in listed, listed
        p._history_hover(f"entry{len(h.entries) - 2}")
        shot("10-history")
        p.open_entry(h.entries.index(spoken[-1]))
        root.update()
        assert not p.in_history and p.dictated and p.mode.get() == spoken[-1]["mode"]
        assert p._get(p.source) == spoken[-1]["source"] and p._get(p.result) == spoken[-1]["result"]
        assert "From history" in p.status.get() and not p.busy
        calls = len(Fake.calls)
        shot("10b-from-history")
        p._rerun()                                # the stored answer is reused, Claude is not asked
        assert len(Fake.calls) == calls and p.status.get() == "Ready · copied"
        # an entry past the limit disappears, on screen and on disk
        h.entries[0]["at"] -= 5 * 3600; first = h.entries[0]["source"]; count = len(h.entries)
        p._tend_history()
        assert len(h.entries) == count - 1 and all(e["source"] != first or e["at"] > time.time() - 86400 for e in h.entries)
        assert len(json.load(open(recast.history_path(), encoding="utf-8"))) == count - 1
        # turning history off in Settings deletes the file; nothing new is kept
        p.toggle_history(); p.toggle_settings()
        assert p.in_settings and not p.in_history
        shot("10c-settings-history")
        p.set_vars["history_hours"].set("0")
        p.save_settings()
        assert not p.in_settings and not os.path.exists(recast.history_path()) and not h.entries
        p.toggle_history(); root.update()
        assert "History is off" in p.history_list.get("1.0", "end")
        shot("10d-history-off")
        p._escape()
        assert not p.in_history and p.visible
        p.open_with("kept nowhere", "light")
        root.after(2500, step17)

    def step17():
        assert p._get(p.result).strip() == LIGHT and not os.path.exists(recast.history_path())
        # back on: kept again, and Clear history empties it
        cfg = dict(p.cfg, history_hours=168); p.apply_config(cfg)
        p._rerun(force=True)
        root.after(2500, step18)

    def step18():
        assert len(p.history.entries) == 1 and os.path.exists(recast.history_path())
        p.toggle_history(); root.update()
        assert "7 days" in p.history_note.get(), p.history_note.get()
        p.clear_history()
        assert not p.history.entries and not os.path.exists(recast.history_path())
        assert "Nothing yet" in p.history_list.get("1.0", "end")
        p._escape()
        root.after(300, step19)

    def step19():
        # ---- staying on top: the pin button, the setting, and that it is remembered
        top = lambda: int(root.attributes("-topmost"))
        saved = lambda: json.load(open(recast.config_path(), encoding="utf-8"))["always_on_top"]
        assert p.pinned and top() == 1 and p.pin_button.cget("style") == "IconPinned.TButton"
        p.status.set("Ready")
        p.pin_button.event_generate("<Enter>"); root.update()
        shot("11a-pinned")
        p._hint("")
        assert p.status.get() == "Ready"            # the hint gives the status line back
        p._hint(("Settings",)); p.toggle_settings() # a real message while a hint shows...
        p._hint("")
        assert p.status.get() == "Settings"         # ...stays when the mouse leaves the icon
        p.toggle_settings(); p.status.set("Ready"); root.update()
        # hovering the icons never changes the window's size, whatever the hint's length
        width = root.winfo_reqwidth()
        head = p.mic_button.master
        icons = [w for w in head.winfo_children() if w.winfo_class() == "TButton"]
        assert len(icons) == 5, icons
        shown = []
        for icon in icons:
            icon.event_generate("<Enter>"); root.update()
            shown.append(p.status.get())
            assert root.winfo_reqwidth() == width, (p.status.get(), root.winfo_reqwidth(), width)
            icon.event_generate("<Leave>"); root.update()
            assert p.status.get() == "Ready"
        print("hints:", shown)
        assert shown[2].startswith("Stays on top") and shown[3] == "Settings" and all(shown), shown
        assert p._hint(("far too long to fit " * 20,)) is None and p.status.get() == "Ready"
        p.pin_button.invoke(); root.update()
        assert not p.pinned and top() == 0 and saved() is False
        assert p.pin_button.cget("style") == "Icon.TButton"
        assert p.status.get() == "No longer stays on top", p.status.get()
        shot("11b-unpinned")
        p.toggle_settings(); root.update()
        assert p.in_settings and p.set_vars["always_on_top"].get() is False
        shot("11c-settings-pin")
        p.pin_button.invoke()                        # the button and the switch stay in step
        assert p.pinned and p.set_vars["always_on_top"].get() is True and saved() is True
        p.set_vars["always_on_top"].set(False)
        p.save_settings(); root.update()
        assert not p.in_settings and not p.pinned and top() == 0 and saved() is False
        assert p.pin_button.cget("style") == "Icon.TButton"
        # closing and opening again keeps the choice, and so does a fresh start
        p.hide(); p.open_with("", "light"); root.update()
        assert top() == 0
        assert recast.load_config()["always_on_top"] is False
        # a config file from before this setting existed means "on top", as before
        old = dict(recast.load_config()); old.pop("always_on_top")
        open(recast.config_path(), "w", encoding="utf-8").write(json.dumps(old))
        assert recast.load_config()["always_on_top"] is True
        p.toggle_pin(); root.update()
        for _ in range(20):                          # the window manager applies it a moment later
            if top() == 1:
                break
            time.sleep(0.05); root.update()
        assert p.pinned and top() == 1 and saved() is True
        # ---- open, but the person is working in another window (it may be covered)
        p._set(p.source, "half-written thought")
        p.plat.foreground_window = lambda: 4242
        p.plat.is_type_only = lambda hwnd, names: False
        p.plat.capture = lambda grab_all: ("", False, None)
        assert not p._in_front()
        calls = len(Fake.calls)
        p.on_hotkey("light"); root.update()          # nothing to capture: back as it was
        assert p.visible and p._get(p.source).strip() == "half-written thought" and p.target == 4242
        assert len(Fake.calls) == calls
        p.voice_key_latched = False
        p._voice_hotkey(); root.update()             # speaking adds to what is there
        assert p.listening and p._get(p.source).strip() == "half-written thought"
        p.stop_listening(cancel=True); p.voice_key_latched = False
        p.toggle_settings(); assert p.in_settings
        p.plat.capture = lambda grab_all: ("帮我看看 the new selection", False, None)
        p.on_hotkey("deep"); root.update()           # something selected there: a fresh start
        assert not p.in_settings and p.mode.get() == "deep"
        assert p._get(p.source).strip() == "帮我看看 the new selection"
        root.after(2500, step20)

    def step20():
        assert p._get(p.result).strip() == DEEP
        p.plat.foreground_window = lambda: None      # the window itself has the keyboard
        p.plat.capture = lambda grab_all: ("must not be taken", False, None)
        p.on_hotkey("light"); root.update()          # in use: the hotkey only switches mode
        assert p.mode.get() == "light" and p._get(p.source).strip() == "帮我看看 the new selection"
        root.after(2500, step21)

    def step21():
        assert p._get(p.result).strip() == LIGHT
        # ---- transparency: four levels, in Settings (tried out live) and on Ctrl+T
        alpha = lambda: round(float(root.attributes("-alpha")), 2)
        kept = lambda: json.load(open(recast.config_path(), encoding="utf-8")).get("transparency")
        assert recast.TRANSPARENCY_ALPHA == (1.0, 0.9, 0.8, 0.65) and len(recast.TRANSPARENCY_CHOICES) == 4
        assert recast.transparency_level(p.cfg) == 0 and alpha() == 1.0
        root.geometry("+300+420"); root.update()     # low on the screen, then open Settings
        p.toggle_settings(); root.update()
        bottom = root.winfo_rooty() + root.winfo_height()
        print("settings height", root.winfo_height(), "bottom", bottom, "screen", root.winfo_screenheight())
        assert bottom <= root.winfo_screenheight() - 40, bottom      # Save stays above the taskbar
        assert p.set_vars["transparency"].get() == "0"
        name, track = p.set_rows["transparency"]
        buttons = track.winfo_children()
        assert [b.cget("text") for b in buttons] == ["None", "Low", "Medium", "High"]
        buttons[2].invoke(); root.update()           # picking a level shows it at once
        assert alpha() == 0.8 and kept() in (None, 0)
        shot("12a-settings-transparency")
        p.toggle_settings(); root.update()           # leaving without Save drops it
        assert alpha() == 1.0 and recast.transparency_level(p.cfg) == 0
        p.toggle_settings(); p.set_rows["transparency"][1].winfo_children()[3].invoke()
        p.save_settings(); root.update()
        assert not p.in_settings and alpha() == 0.65 and kept() == 3
        p.hide(); p.open_with("", "light")           # reopening fades in to the chosen level
        root.after(400, step22)

    def step22():
        alpha = lambda: round(float(root.attributes("-alpha")), 2)
        kept = lambda: json.load(open(recast.config_path(), encoding="utf-8")).get("transparency")
        assert alpha() == 0.65, alpha()
        assert recast.transparency_level(recast.load_config()) == 3      # a fresh start keeps it
        p.source.focus_force(); root.update()
        p._set(p.source, "ab"); p.source.mark_set("insert", "end-1c")
        seen = []
        for _ in range(4):                           # Ctrl+T walks the four levels and wraps
            p.source.event_generate("<Control-t>"); root.update()
            seen.append((alpha(), kept(), p.status.get()))
        assert [a for a, _, _ in seen] == [1.0, 0.9, 0.8, 0.65], seen
        assert [k for _, k, _ in seen] == [0, 1, 2, 3], seen
        assert seen[2][2] == "Transparency: medium", seen
        assert p._get(p.source).strip() == "ab"      # the keys did not swap the letters
        for bad in ("7", -1, "x", None, [2]):
            assert recast.transparency_level({"transparency": bad}) == 0
        p.cfg["transparency"] = 0; p._apply_alpha(); assert alpha() == 1.0
        step23()

    # ---- auto copy: a finished rewrite goes to the clipboard, and from then on
    # the text that was there before is not put back
    put_back = []

    def clip(text):
        root.clipboard_clear(); root.clipboard_append(text)

    def step23():
        assert recast.DEFAULTS["auto_copy"] is True and p.cfg["auto_copy"] is True
        p.plat.set_clipboard = lambda text, private=False: put_back.append((text, private)) and False
        p.hide(); clip("mine")
        p.open_with("copy me", "deep"); p.saved_clipboard = "mine"   # as after a capture
        assert p.busy and root.clipboard_get() == "mine"             # nothing is copied while it writes
        root.after(2500, step23b)

    def step23b():
        assert p.status.get() == "Ready · copied" and root.clipboard_get() == DEEP, p.status.get()
        assert put_back == [(DEEP, True)], put_back                  # marked like a paste
        assert p.saved_clipboard is None
        p.hide()
        assert root.clipboard_get() == DEEP and put_back == [(DEEP, True)], "Esc put the old text back"
        # closed before the rewrite arrives: nothing is copied and the old text is put back
        del put_back[:]; clip("mine")
        p.open_with("copy me too", "light"); p.saved_clipboard = "mine"
        assert p.busy
        p.hide()
        assert put_back == [("mine", True)], put_back
        root.after(2500, step23c)

    def step23c():
        assert root.clipboard_get() == "mine" and put_back == [("mine", True)], "a cancelled rewrite was copied"
        # switched off under the gear: as before version 14
        p.open_with("", "light"); p.toggle_settings(); root.update()
        assert p.set_vars["auto_copy"].get() is True
        shot("12-settings-auto-copy")
        p.set_vars["auto_copy"].set(False); p.save_settings(); root.update()
        assert recast.load_config()["auto_copy"] is False and p.cfg["auto_copy"] is False
        del put_back[:]
        p.hide(); p.open_with("leave my clipboard", "light"); p.saved_clipboard = "mine"
        root.after(2500, step23d)

    def step23d():
        assert p.status.get() == "Ready" and p._get(p.result) == LIGHT, p.status.get()
        assert root.clipboard_get() == "mine" and put_back == [] and p.saved_clipboard == "mine"
        p.hide()
        assert put_back == [("mine", True)], put_back                # put back on close, as before
        p.open_with("", "light"); p._set(p.result, LIGHT); p.copy_result()
        assert root.clipboard_get() == LIGHT and p.status.get() == "Copied"
        step24()

    # ---- starting with Windows: a switch under the gear that asks the platform,
    # keeps nothing in the config, and says so when Windows refuses
    def step24():
        switch = [w for w in p.settings_page.winfo_children()
                  if "text" in w.keys() and "when Windows starts" in str(w.cget("text"))]
        assert len(switch) == 1 and p.plat.autostart() is False
        p.toggle_settings(); root.update()
        assert p.in_settings and p.set_vars["autostart"].get() is False
        switch[0].invoke(); root.update()
        shot("13-settings-start-with-windows")
        p.save_settings(); root.update()
        assert not p.in_settings and p.plat.autostart() is True
        assert p.status.get() == "Recast will start with Windows", p.status.get()
        assert "autostart" not in recast.load_config()
        p.toggle_settings(); root.update()
        assert p.set_vars["autostart"].get() is True          # read back from the platform
        p.save_settings(); root.update()
        assert p.plat.autostart() is True and p.status.get() == ""   # saved again: nothing to say
        # Windows refuses: the page stays, says why, and the switch goes back
        asked = []
        p.plat.set_autostart = lambda on: asked.append(on) or "Windows said no."
        p.toggle_settings(); root.update()
        switch[0].invoke(); p.save_settings(); root.update()
        assert asked == [False] and p.in_settings and p.set_vars["autostart"].get() is True
        assert p.set_message.get() == "Saved, except for starting with Windows. Windows said no."
        del p.plat.set_autostart
        switch[0].invoke(); p.save_settings(); root.update()
        assert not p.in_settings and p.plat.autostart() is False
        assert p.status.get() == "Recast will no longer start with Windows"
        # started by Windows where no tray icon can be had: the window opens after all
        p.hide(); root.update()
        p.started_by_windows("Running", "the hint")
        assert p.visible and p.status.get() == "Running" and p.result_hint.cget("text") == "the hint"
        # with an icon it stays closed, and only speaks up when a hotkey is taken
        class Icon(recast.StubTray):
            active, said = True, []
            def notify(self, title, text): Icon.said.append((title, text))
        p.hide(); root.update(); p.tray = Icon()
        p.started_by_windows("Running", "the hint")
        assert not p.visible and Icon.said == []
        p.failed_hotkeys = ["light"]
        p.started_by_windows("Hotkey unavailable", "Ctrl+Alt+Space is already used by another app.\nPick another.")
        assert not p.visible and Icon.said == [
            ("Recast: a hotkey is unavailable", "Ctrl+Alt+Space is already used by another app.")], Icon.said
        p.failed_hotkeys = []; p.tray = recast.StubTray()
        print("ui steps ok")
        p.quit()

    step0()


recast.main()

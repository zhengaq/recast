"""Runs under Windows Python (Wine): the real app with a fake backend. Dumps
popup state to a JSON file so an outside driver can check it."""
import ctypes, json, os, sys, time
sys.path.insert(0, sys.argv[1])
os.environ["APPDATA"] = sys.argv[2]
if os.environ.get("VOICE_LOCAL"):             # where the speech library and models were staged
    os.environ["LOCALAPPDATA"] = os.environ["VOICE_LOCAL"]
STATE = sys.argv[3]
sys.stdout = sys.stderr = open(STATE + ".log", "w", encoding="utf-8", buffering=1)
import recast

LIGHT = "Could you take a look at why the export button does nothing in Safari?"
DEEP = "I want the export button to work in Safari. It does nothing there, and I'd like to understand why."

class Fake:
    name = "fake"
    def __init__(self, cfg): pass
    def stream(self, system, user, mode, cancelled):
        Fake.last_user = user
        text = DEEP if mode == "deep" else LIGHT
        for word in text.split(" "):
            if cancelled(): return
            time.sleep(float(os.environ.get("WORD_DELAY", "0.02")))   # set it higher for a slow answer
            yield word + " "

if os.environ.get("REAL_BACKEND") != "1":      # set it to drive the real Claude Code backend
    recast.make_backend = lambda cfg: Fake(cfg)
def layered_alpha(hwnd):
    """What Windows itself holds for the window: 255 = solid."""
    from ctypes import wintypes
    u32 = ctypes.windll.user32
    u32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
    u32.GetLayeredWindowAttributes.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD),
                                               ctypes.POINTER(ctypes.c_ubyte), ctypes.POINTER(wintypes.DWORD)]
    if not hwnd or not u32.GetWindowLongW(hwnd, -20) & 0x80000:      # not a layered window
        return 255
    key, alpha, flags = wintypes.DWORD(), ctypes.c_ubyte(), wintypes.DWORD()
    if not u32.GetLayeredWindowAttributes(hwnd, ctypes.byref(key), ctypes.byref(alpha), ctypes.byref(flags)):
        return -1
    return alpha.value if flags.value & 0x2 else 255

Real = recast.Popup

class Spy(Real):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.root.after(1200, self.hide)      # dismiss the welcome popup
        self.root.after(150, self.dump)
    def insert(self):
        print("insert start", time.time(), flush=True)
        super().insert()
        print("insert end", time.time(), flush=True)
    def hide(self):
        print("hide", time.time(), flush=True)
        super().hide()
    def on_hotkey(self, mode):
        print("hotkey", mode, time.time(), flush=True)
        super().on_hotkey(mode)
        print("hotkey handled", time.time(), flush=True)
    def dump(self):
        print("dump", round(time.time(), 2), self.visible, flush=True)
        state = dict(visible=self.visible, status=self.status.get(), mode=self.mode.get(),
                     source=self._get(self.source), result=self._get(self.result),
                     target=self.target or 0, own=self._own_hwnd() or 0, busy=self.busy,
                     fg=self.plat.foreground_window() or 0, t=time.time(),
                     notes=self._get(self.notes), note_action=self.note_action,
                     account=self.account, signing_in=self.signing_in,
                     paused=self.paused, tray=bool(self.tray.active), pid=os.getpid(),
                     failed=self.failed_hotkeys, hint=self.result_hint.cget("text"),
                     in_settings=self.in_settings, listening=self.listening,
                     in_history=self.in_history, history=len(self.history.entries),
                     transcribing=self.transcribing, dictated=self.dictated,
                     level=round(getattr(self.recorder, "level", 0.0), 2),
                     last_user=getattr(Fake, "last_user", ""),
                     process=self.process_var.get() if self.in_settings else "",
                     pinned=self.pinned, autostart=bool(self.plat.autostart()),
                     focus=str(self.root.focus_get()),
                     alpha=layered_alpha(self._own_hwnd()), see_through=recast.transparency_level(self.cfg),
                     topmost=bool(ctypes.windll.user32.GetWindowLongW(
                         ctypes.c_void_p(self._own_hwnd() or 0), -20) & 0x8))
        press = os.path.join(os.path.dirname(STATE), "press_pin")
        if os.path.exists(press):                 # an outside driver clicks the pin
            os.remove(press)
            self.pin_button.invoke()
        press = os.path.join(os.path.dirname(STATE), "press_autostart")
        if os.path.exists(press):                 # an outside driver flips the switch under the gear and saves
            os.remove(press)
            self._on_tray("settings")
            for child in self.settings_page.winfo_children():
                if "text" in child.keys() and "when Windows starts" in str(child.cget("text")):
                    child.invoke()
            self.save_settings()
        if os.path.exists(os.path.join(os.path.dirname(STATE), "hang")):   # play dead
            os.remove(os.path.join(os.path.dirname(STATE), "hang"))
            time.sleep(600)
        press = os.path.join(os.path.dirname(STATE), "press_sign_in")
        if os.path.exists(press):                 # an outside driver asks for the button
            os.remove(press)
            self.note_button.invoke()
        tmp = STATE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False)
        os.replace(tmp, STATE)
        self.root.after(150, self.dump)

if os.environ.get("NO_TRAY") == "1":          # as if the tray thread had died
    recast.make_tray = lambda *a: recast.StubTray()
if os.environ.get("NO_KEEP") == "1":        # as before v8: the window never moves itself up
    Spy._keep_on_screen = lambda self: None
_variant = os.environ.get("KEEP_VARIANT", "")
if _variant:
    import re as _re
    def _keep(self):
        px, root = self.look.px, self.root
        if not self.visible: return
        root.update_idletasks()
        room = root.winfo_screenheight() - px(56)
        if "compact" in _variant and self.in_settings:
            for child in self.settings.grid_slaves():
                if str(child.grid_info().get("pady")) == str(px(4)):
                    child.grid_configure(pady=px(1))
            root.update_idletasks()
        def move():
            placed = _re.search(r"\+(-?\d+)\+(-?\d+)$", root.geometry())
            x, y = int(placed.group(1)), int(placed.group(2))
            top = max(px(8), room - root.winfo_reqheight())
            print("move", y, "->", top, flush=True)
            if y > top:
                if "plat" in _variant:
                    ctypes.windll.user32.SetWindowPos(ctypes.c_void_p(self._own_hwnd()), None, x, top, 0, 0, 0x0001 | 0x0004 | 0x0010)
                else:
                    root.geometry(f"+{x}+{top}")
        if "later" in _variant: root.after(60, move)
        elif "move" in _variant or "plat" in _variant: move()
    Spy._keep_on_screen = _keep
recast.Popup = Spy
recast.main()

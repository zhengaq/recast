"""Open every view of the popup on the screen it is given and check that all
of it stays on that screen: a long rewrite with notes, Settings, History, each
size from 85% to 150%, and a second monitor beside the first.

    fit_screens.py <repo> <scratch APPDATA> <shots> [light|dark]

The screen is the display it runs on, so fit_linux.sh runs it once for each
screen size and scaling. fit_wine.sh runs it with a Windows Python under Wine,
where the free part of the screen comes from Windows itself; there it writes
what it found to the file named in FIT_LOG and its screenshots to FIT_SHOTS."""
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, sys.argv[1])
os.environ["APPDATA"] = sys.argv[2]
shots = sys.argv[3]
if os.environ.get("FIT_LOG"):      # Wine's Python dies if its output is sent to a file from outside
    sys.stdout = sys.stderr = open(os.environ["FIT_LOG"], "w", encoding="utf-8", buffering=1)
import recast  # noqa: E402

recast.save_config(dict(recast.DEFAULTS, theme=sys.argv[4] if len(sys.argv) > 4 else "dark"))

LONG = (("I'm trying to get the export button working in Safari. It works in Chrome but does nothing in "
        "Safari, and I'd like to understand the cause rather than just patch it. ") * 12).strip()
NOTES = ("• \"take a look at\" stands for 帮我看看: the natural casual way to ask someone to investigate.\n"
         "• \"does nothing\" for 没反应: English describes the missing effect rather than a missing reaction.\n"
         "• Another point that is fairly long, so that the notes take several lines of the card they are in.\n"
         "• And one more point of about the same length, to push the notes card to its full height here.\n"
         "Worth adding: which Safari version you tested, and whether the console shows anything at all.")
DRAFT = "帮我看看为什么 export button 在 Safari 上没反应, Chrome 上是好的。" * 6


class Fake:
    """Stands in for Claude Code: a long rewrite, long notes, signed in."""
    name = "claude_code"
    slow = False

    def __init__(self, cfg):
        self.cfg = cfg

    def account(self):
        return {"state": "signed_in", "where": "WSL (Ubuntu)", "detail": "",
                "email": "avery@example.com", "plan": "max"}

    def sign_in(self):
        return 0

    def stream(self, system, user, mode, cancelled):
        if system == recast.PROMPT_EXPLAIN:
            yield NOTES
        elif Fake.slow:
            for word in LONG.split(" "):
                if cancelled():
                    return
                time.sleep(0.012)
                yield word + " "
        else:
            yield LONG


recast.make_backend = lambda cfg: Fake(cfg)
ref, lines = {}, []


class Spy(recast.Popup):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        ref["p"] = self
        self.root.after(600, start)


recast.Popup = Spy


def settle():
    root = ref["p"].root
    for _ in range(3):
        root.update()
        time.sleep(0.08)
    root.update()


def inside(name, shot=True):
    """The whole window is within the free part of its screen, and so is what it holds."""
    p = ref["p"]
    root = p.root
    settle()
    left, top, right, bottom = p._room()
    x, y, w, h = root.winfo_rootx(), root.winfo_rooty(), root.winfo_width(), root.winfo_height()
    if shot and not recast.IS_WINDOWS:
        subprocess.run(["import", "-window", "root", os.path.join(shots, name + ".png")], check=True)
    elif shot and os.environ.get("FIT_SHOTS"):      # under Wine: the Linux tool, on the Linux path
        subprocess.run(["cmd", "/c", "start", "/wait", "/unix", "/usr/bin/import", "-window", "root",
                        os.environ["FIT_SHOTS"] + "/" + name + ".png"])
    lines.append(f"{name:20s} scale {p.look.scale:.2f}  window {w}x{h} at {x},{y}  "
                 f"room {left},{top} to {right},{bottom}")
    assert left - 1 <= x and x + w <= right + 1, f"{name}: off the side: {lines[-1]}"
    assert top - 1 <= y and y + h <= bottom + 1, f"{name}: off the top or bottom: {lines[-1]}"
    assert w == root.winfo_reqwidth() and h == root.winfo_reqheight(), f"{name}: cut: {lines[-1]}"
    return x, y, w, h


def seen(widget):
    """A widget is drawn, and inside the window."""
    root = ref["p"].root
    assert widget.winfo_ismapped(), widget
    assert widget.winfo_rooty() + widget.winfo_height() <= root.winfo_rooty() + root.winfo_height(), widget
    assert widget.winfo_rootx() + widget.winfo_width() <= root.winfo_rootx() + root.winfo_width(), widget


def marks():
    """Each box that holds more than it shows has its scroll mark, and no other box has one."""
    p = ref["p"]
    for box, mark in zip((p.source, p.result, p.notes), p.thumbs):
        if not box.winfo_ismapped():
            continue
        first, last = box.yview()
        assert mark.winfo_ismapped() == (last - first < 0.999), (box, first, last, mark.winfo_ismapped())


def lines_of(box):
    p = ref["p"]
    pixels, line, gap = p._measure(box)
    return (int(box.master["height"]) + gap) / line


def start():
    p = ref["p"]
    root = p.root

    def die(exc_type, exc, trace):         # a failed step must stop the run, not hang it
        import traceback
        traceback.print_exception(exc_type, exc, trace)
        print("\n".join(lines), flush=True)
        os._exit(1)

    root.report_callback_exception = die
    p.open_with("", "light")
    inside("1-empty")
    if recast.IS_WINDOWS:              # what Windows says is free, for the mouse's screen and the window's
        wide, high = root.winfo_screenwidth(), root.winfo_screenheight()
        for area in (p.plat.work_area(None), p.plat.work_area(p._own_hwnd()), p.plat.work_area(12345678)):
            assert area and 0 <= area[0] < area[2] <= wide and 0 <= area[1] < area[3] <= high, area
        lines.append(f"{'':20s} Windows gives {p.plat.work_area(p._own_hwnd())} of {wide}x{high} as free")
    assert round(p.look.scale / p.base_scale, 2) == min(1.0, p._zoom()), (p.look.scale, p.base_scale)
    p.open_with(DRAFT, "deep")
    root.after(500, long_result)


def long_result():
    p = ref["p"]
    assert p._get(p.result) == LONG and not p.busy
    inside("2-long-result")
    seen(p.insert_button)
    assert 3 <= lines_of(p.result) <= 20 and lines_of(p.source) >= 1
    marks()
    p.explain()
    p.root.after(500, with_notes)


def with_notes():
    p = ref["p"]
    assert p._get(p.notes).strip() == NOTES and p.note_card.winfo_ismapped()
    inside("3-with-notes")
    seen(p.insert_button)
    assert lines_of(p.result) >= 3 and lines_of(p.notes) >= 2 and lines_of(p.source) >= 1
    # the result is the last to give way: while the other two have room to give, it keeps six lines
    if lines_of(p.result) < 6:
        assert lines_of(p.notes) <= 2.01 and lines_of(p.source) <= 1.01, (lines_of(p.notes), lines_of(p.source))
    marks()
    # a draft that grows while typing never pushes Insert off the screen
    p.source.focus_force()
    p.source.insert("end", "\nmore\nand more\nand more still")
    p.source.event_generate("<KeyRelease>")
    inside("3b-longer-draft", shot=False)
    seen(p.insert_button)
    p.open_settings()
    p.root.after(400, settings)


def settings():
    p = ref["p"]
    assert p.in_settings
    inside("4-settings")
    save = [w for w in p.page_button.master.winfo_children() if w.cget("text") == "Save"][0]
    seen(save)
    canvas = p.set_canvas
    need = p.set_inner.winfo_reqheight()
    assert p.set_scrolls == (need > canvas.winfo_height()), (need, canvas.winfo_height())
    lines.append(f"{'':20s} settings page {need} high in {canvas.winfo_height()}, "
                 f"{'scrolls' if p.set_scrolls else 'fits'}{', rows tightened' if p.set_tight else ''}")
    if p.set_scrolls:
        assert p.set_mark.winfo_ismapped(), "Settings scrolls without a scroll mark"
        assert canvas.yview()[0] == 0.0
        wheel = lambda down: (canvas.event_generate("<MouseWheel>", x=20, y=20, delta=-120 if down else 120)
                              if recast.IS_WINDOWS else            # X sends the wheel as two buttons
                              canvas.event_generate("<Button-5>" if down else "<Button-4>", x=20, y=20))
        wheel(True)
        settle()
        assert canvas.yview()[0] > 0.0, "the wheel did not scroll Settings"
        last = p.set_entries[2]                                   # the voice hotkey, low on the page
        last.focus_force()
        settle()
        top = last.winfo_rooty() - canvas.winfo_rooty()
        assert 0 <= top and top + last.winfo_height() <= canvas.winfo_height(), "the field is not in view"
        for _ in range(8):
            wheel(False)
        settle()
        assert canvas.yview()[0] == 0.0
    else:
        assert not p.set_mark.winfo_ismapped()
    # more rows (another model, an API key) and it still fits or scrolls
    p.set_vars["model"].set("other")
    p._settings_model_changed()
    inside("4b-settings-more-rows", shot=False)
    seen(save)
    p.set_vars["backend"].set("api")
    p._settings_backend_changed()
    inside("4c-settings-api", shot=False)
    seen(save)
    p._settings_show("updates")
    inside("5-updates")
    seen(save)
    p.toggle_settings()
    for index in range(30):
        p.history.add("light", "opus", "draft %d " % index * 12, "rewrite number %d " % index * 20)
    p.toggle_history()
    p.root.after(300, history)


def history():
    p = ref["p"]
    assert p.in_history
    inside("6-history")
    assert 4 <= int(p.history_list["height"]) <= 18
    seen(p.history_list)
    p.toggle_history()
    inside("6b-back", shot=False)
    assert p._get(p.result) == LONG and p.note_card.winfo_ismapped()
    sizes()


def sizes():
    """Ctrl+plus and Ctrl+minus walk the sizes; what the window shows survives each."""
    p = ref["p"]
    root = p.root
    saved = lambda: json.load(open(recast.config_path(), encoding="utf-8")).get("size")
    p.source.focus_force()
    settle()
    draft = p._get(p.source)
    widths = {}
    for want in (115, 130, 150):
        p.source.event_generate("<Control-plus>")
        x, y, w, h = inside(f"7-size-{want}", shot=want == 150)
        widths[want] = w
        assert saved() == want and p.set_vars["size"].get() == str(want)
        zoom = round(p.look.scale / p.base_scale, 2)
        assert zoom == min(want / 100, p._zoom()), (zoom, want)
        assert p.status.get() == (f"Size: {want}%" if zoom == want / 100 else
                                  f"Size: {round(zoom * 100)}%, as large as fits"), p.status.get()
        # nothing was lost on the way
        assert p._get(p.source) == draft and p._get(p.result) == LONG
        assert p._get(p.notes).strip() == NOTES and p.note_card.winfo_ismapped()
        assert root.focus_get() is p.source
        seen(p.insert_button)
        marks()
    p.source.event_generate("<Control-plus>")                    # 150% is the largest
    assert saved() == 150
    # Settings at the largest size the screen takes, and a size picked there
    p.open_settings()
    inside("7b-settings-150")
    assert p.set_vars["size"].get() == "150"
    p.set_vars["size"].set("85")
    p.save_settings()
    assert not p.in_settings and saved() == 85
    x, y, w, h = inside("8-size-85")
    assert round(p.look.scale / p.base_scale, 2) == min(0.85, p._zoom())
    assert w < widths[115] and p._get(p.result) == LONG
    for want in (70, 85):                                          # 85% is the smallest
        p.source.event_generate("<Control-minus>")
        assert saved() == 85
    p.source.event_generate("<Control-Key-0>")
    assert saved() == 100
    inside("8b-size-100", shot=False)
    # a rewrite that is still arriving keeps arriving in the rebuilt window
    Fake.slow = True
    p.cache.clear()
    p._rerun(force=True)
    root.after(400, mid_stream)


def mid_stream():
    p = ref["p"]
    assert p.busy and 0 < len(p._get(p.result)) < len(LONG), (p.busy, len(p._get(p.result)), p.status.get())
    p.source.event_generate("<Control-plus>")
    assert p.busy
    p.root.after(6500, after_stream)


def after_stream():
    p = ref["p"]
    assert not p.busy and p._get(p.result) == LONG, len(p._get(p.result))
    assert p.status.get() == "Ready · copied", p.status.get()
    inside("9-resized-mid-stream", shot=False)
    p.source.event_generate("<Control-Key-0>")
    Fake.slow = False
    two_screens()


def two_screens():
    """A second monitor to the right, with its taskbar at the top: text taken
    from a window there opens the popup there, at a size that monitor fits."""
    p = ref["p"]
    root = p.root
    wide, high = root.winfo_screenwidth(), root.winfo_screenheight()
    half, bar = wide // 2, round(40 * p.base_scale)
    first, second = (0, 0, half, high - bar), (half, bar, wide, high)
    target = 4242

    def work_area(hwnd=None):
        if hwnd == target:
            return second
        if hwnd and p.visible:
            return second if root.winfo_rootx() + root.winfo_width() // 2 >= half else first
        return first

    p.plat.work_area = work_area
    p.plat.window_rect = lambda hwnd: (half + 20, bar + 20, wide - 20, high - 20) if hwnd == target else None
    p.hide()
    p.target = target
    p.open_with(DRAFT, "deep")
    settle()
    x, y, w, h = inside("10-second-screen")
    assert x >= half and y >= bar, (x, y, half, bar)
    assert p._room() == (half + round(8 * p.base_scale), bar + round(8 * p.base_scale),
                         wide - round(8 * p.base_scale), high - round(8 * p.base_scale)), p._room()
    assert round(p.look.scale / p.base_scale, 2) == min(1.0, p._zoom())
    p.explain()
    root.after(500, second_screen_notes)


def second_screen_notes():
    p = ref["p"]
    assert p.note_card.winfo_ismapped()
    x, y, w, h = inside("10b-second-screen-notes", shot=False)
    assert x >= p.root.winfo_screenwidth() // 2
    seen(p.insert_button)
    p.open_settings()
    inside("10c-second-screen-settings", shot=False)
    p.toggle_settings()
    # Settings asked for while the window is closed opens at a height that fits
    p.hide()
    p.open_settings()
    p.show()
    inside("10d-settings-from-closed", shot=False)
    p.toggle_settings()
    # opened from the tray with no window to return to: the screen the mouse is on, here the first
    p.hide()
    p.target = None
    p.open_with("", "light")
    x, y, w, h = inside("11-first-screen-again", shot=False)
    assert x + w <= p.root.winfo_screenwidth() // 2, (x, w)
    print("\n".join(lines))
    print("fit steps ok", flush=True)
    p.quit()


recast.main()

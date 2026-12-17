"""Runs under Windows Python (Wine): the ctypes layer without any UI."""
import ctypes, sys, time
sys.path.insert(0, sys.argv[1])
import recast
assert recast.IS_WINDOWS
assert ctypes.sizeof(recast._INPUT) == 40, ctypes.sizeof(recast._INPUT)
p = recast.WindowsPlatform()
assert p.already_running() is False
assert recast.WindowsPlatform().already_running() is True
for text in ("hello", "帮我看看这个 bug，为什么 export 没反应 🙂", "line1\r\nline2", "x" * 50000):
    assert p.set_clipboard(text) is True
    assert p.get_clipboard() == text, (text[:20], (p.get_clipboard() or "")[:20])
# Text that only passes through the clipboard is marked so that Windows keeps
# it out of the clipboard history and the synced clipboard; a plain copy is not.
marks = [recast._user32.RegisterClipboardFormatW(name) for name in recast._CLIPBOARD_PRIVATE]
assert len(marks) == 3 and all(marks), marks
has = lambda: [bool(recast._user32.IsClipboardFormatAvailable(mark)) for mark in marks]
assert p.set_clipboard("passing through 帮我", private=True) is True
assert p.get_clipboard() == "passing through 帮我" and has() == [True, True, True], has()
recast._user32.OpenClipboard(None)
for mark in marks[1:]:
    block = recast._user32.GetClipboardData(mark)
    assert block and ctypes.c_uint32.from_address(recast._kernel32.GlobalLock(block)).value == 0
    recast._kernel32.GlobalUnlock(block)
recast._user32.CloseClipboard()
assert p.set_clipboard("a plain copy") is True and has() == [False, False, False], has()
print("clipboard marks ok")
seq = recast._user32.GetClipboardSequenceNumber()
p.set_clipboard("again")
assert recast._user32.GetClipboardSequenceNumber() != seq
hits = []
failed = p.start_hotkeys({"light": recast.parse_hotkey("ctrl+alt+space"), "deep": recast.parse_hotkey("ctrl+alt+shift+space")}, hits.append)
assert failed == [], failed
q = recast.WindowsPlatform()
failed2 = q.start_hotkeys({"light": recast.parse_hotkey("ctrl+alt+space")}, hits.append)
print("second registration of the same hotkey refused:", failed2)
q.stop_hotkeys()
t = p._thread
p.stop_hotkeys()
assert not t.is_alive()
assert p.start_hotkeys({"light": recast.parse_hotkey("ctrl+alt+space")}, hits.append) == []
p.stop_hotkeys()
assert p.is_window(0) is False and p.is_type_only(0, []) is True
print("win unit ok")

# ---- tray layer (v4) ----
import os, tempfile
assert ctypes.sizeof(recast._NOTIFYICONDATAW) == 976, ctypes.sizeof(recast._NOTIFYICONDATAW)
assert len(recast.icon_pixels(16)) == 16 * 16 * 4
icon = recast._make_icon(16, "#5856d6")
assert icon, "no icon handle"
os.environ["APPDATA"] = tempfile.mkdtemp()
assert recast.instance_exists() is True          # the mutex made above
assert recast._pid_from_file() is None
recast.write_pid_file()
assert recast._pid_from_file() == os.getpid(), recast._pid_from_file()
recast.remove_pid_file()
assert recast._pid_from_file() is None
assert recast.running_window() is None
assert "older version" in recast.running_status()
assert recast.process_label() == f"python.exe, process {os.getpid()}", recast.process_label()
print("tray layer ok")

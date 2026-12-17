"""Runs under Windows Python (Wine): read Notepad's text, the clipboard and
the foreground window; optionally set the clipboard first."""
import ctypes, json, sys
from ctypes import wintypes
sys.path.insert(0, sys.argv[1])
import recast
u = recast._user32
u.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]; u.FindWindowW.restype = wintypes.HWND
u.FindWindowExW.argtypes = [wintypes.HWND, wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR]; u.FindWindowExW.restype = wintypes.HWND
u.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, ctypes.c_void_p]; u.SendMessageW.restype = ctypes.c_ssize_t
u.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
p = recast.WindowsPlatform()
if len(sys.argv) > 3:
    p.set_clipboard(sys.argv[3])
note = u.FindWindowW("Notepad", None)
edit = u.FindWindowExW(note, None, "Edit", None)
n = u.SendMessageW(edit, 0x000E, 0, None)
buf = ctypes.create_unicode_buffer(n + 1)
u.SendMessageW(edit, 0x000D, n + 1, ctypes.cast(buf, ctypes.c_void_p))
fg = u.GetForegroundWindow()
title = ctypes.create_unicode_buffer(200); u.GetWindowTextW(fg, title, 200)
# Whether what is on the clipboard carries the "do not keep this" marks.
private = all(u.IsClipboardFormatAvailable(u.RegisterClipboardFormatW(name)) for name in recast._CLIPBOARD_PRIVATE)
out = dict(notepad=buf.value, clipboard=p.get_clipboard(), clipboard_private=private, fg_is_notepad=bool(fg) and fg == note, fg_title=title.value,
           notepad_type_only=p.is_type_only(note, recast.DEFAULTS["type_only_apps"]), exe=p._exe_name(note), rect=p.window_rect(note))
with open(sys.argv[2], "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False)

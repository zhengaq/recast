#!/bin/bash
# Under Wine: auto copy (the rewrite goes to the clipboard as soon as it is
# ready) next to the hotkey, with a real Notepad and the real clipboard.
# With it on: the rewrite is on the clipboard, marked private, and stays
# there after Esc and after Enter; the next hotkey still captures the text
# in Notepad, not what is on the clipboard. With it off: the earlier
# clipboard text comes back after each use, as before version 14.
# Fails (exit 1) if any check fails.
set -u
export XDG_RUNTIME_DIR=/run/user/0 WINEPREFIX=/tmp/wineprefix3 WINEDEBUG=-all WINEDLLOVERRIDES="mscoree,mshtml=" DISPLAY=:77
WPY=/tmp/winpy/py/python.exe
E=/tmp/e2e; T='Z:\home\claude\recast-tests'; R='Z:\home\claude\recast'; A='Z:\tmp\e2e\appdata'
S=$E/copyshots
DRAFT='帮我看看为什么 export button 在 Safari 上没反应'
LIGHT='Could you take a look at why the export button does nothing in Safari?'
DEEP="I want the export button to work in Safari. It does nothing there, and I'd like to understand why."
rm -rf $E/appdata $E/state.json $E/state.json.log $S; mkdir -p $E/appdata/Recast $S
printf '\xef\xbb\xbf%s' "$DRAFT" > $E/note.txt
pgrep Xvfb >/dev/null || { Xvfb :77 -screen 0 1280x800x24 >/dev/null 2>&1 & sleep 1; }
pgrep openbox >/dev/null || { openbox >/dev/null 2>&1 & sleep 1; }
wine notepad 'Z:\tmp\e2e\note.txt' >/dev/null 2>&1 & sleep 4
config() { echo "{\"config_version\": 2, \"tray_hint_shown\": true, $1}" > $E/appdata/Recast/config.json; }
start() { rm -f $E/state.json; wine $WPY "$T\\win_harness.py" "$R" "$A" 'Z:\tmp\e2e\state.json' >/dev/null 2>&1 &
  for i in $(seq 60); do [ -f $E/state.json ] && break; sleep 0.5; done; sleep 5; }
stop() { wine $WPY "$T\\win_cli.py" "$R" "$A" --quit 2>/dev/null </dev/null | tr -d '\r'; sleep 2; }
probe() { wine $WPY "$T\\win_probe.py" "$R" 'Z:\tmp\e2e\probe.json' "$@" >/dev/null 2>&1; }
shot() { import -window root $S/$1.png; }
click_notepad() { xdotool mousemove 300 450 click 1; sleep 1; }   # Notepad's text area, below the popup
failed=0
# check <what> <python expression over s (the window's state) and c (Notepad and the clipboard)>
check() {
  probe
  if DRAFT="$DRAFT" LIGHT="$LIGHT" DEEP="$DEEP" python3 - "$2" <<'PY'
import json, os, sys
s = json.load(open("/tmp/e2e/state.json")); c = json.load(open("/tmp/e2e/probe.json"))
s["result"] = s["result"].strip(); s["source"] = s["source"].strip()
DRAFT, LIGHT, DEEP = os.environ["DRAFT"], os.environ["LIGHT"], os.environ["DEEP"]
if not eval(sys.argv[1]):
    print("        window:", {k: s[k] for k in ("visible", "status", "source", "result", "busy")})
    print("        notepad:", repr(c["notepad"]), "clipboard:", repr(c["clipboard"]), "private:", c["clipboard_private"])
    sys.exit(1)
PY
  then echo "ok    $1"; else echo "FAIL  $1"; failed=1; fi
}

echo "== auto copy on (the default)"
start
probe "PREVIOUS CLIP"
click_notepad; xdotool key ctrl+a; sleep 0.3; xdotool key ctrl+alt+space; sleep 4; shot 1-ready
check "1 ready: the rewrite is on the clipboard, marked private, Notepad untouched" \
  's["status"] == "Ready · copied" and s["source"] == DRAFT and s["result"] == LIGHT and c["clipboard"] == LIGHT and c["clipboard_private"] and c["notepad"] == DRAFT'
xdotool key Escape; sleep 2
check "2 Esc: the window closes, the rewrite stays on the clipboard" \
  'not s["visible"] and c["clipboard"] == LIGHT and c["notepad"] == DRAFT and c["fg_is_notepad"]'
xdotool key ctrl+a; sleep 0.3; xdotool key ctrl+alt+shift+space; sleep 4
check "3 the hotkey again: it takes Notepad's text, not the clipboard's, and copies the new rewrite" \
  's["visible"] and s["source"] == DRAFT and s["result"] == DEEP and c["clipboard"] == DEEP'
xdotool key Return; sleep 3
check "4 Enter: inserted into Notepad, and the rewrite is still on the clipboard afterwards" \
  'not s["visible"] and c["notepad"] == DEEP and c["clipboard"] == DEEP and c["clipboard_private"]'
click_notepad; xdotool key ctrl+alt+space; sleep 4
check "5 the hotkey with nothing selected: takes the whole box" \
  's["visible"] and s["source"] == DEEP and s["result"] == LIGHT and c["clipboard"] == LIGHT'
xdotool key Tab; sleep 4
check "6 Tab to the other mode: the clipboard follows the rewrite on screen" \
  's["mode"] == "deep" and s["result"] == DEEP and c["clipboard"] == DEEP'
xdotool key Tab; sleep 1.5
check "7 Tab back (no new request): the clipboard follows again" \
  's["mode"] == "light" and s["result"] == LIGHT and c["clipboard"] == LIGHT and s["status"] == "Ready · copied"'
xdotool key Escape; sleep 1.5
stop

echo "== auto copy on, a slow answer"
export WORD_DELAY=1.0
start
probe "PREVIOUS CLIP"
click_notepad; xdotool key ctrl+a; sleep 0.3; xdotool key ctrl+alt+space; sleep 2.5
check "8 while it is still writing: nothing is copied yet" \
  's["visible"] and s["busy"] and s["source"] == DEEP and c["clipboard"] == DEEP and c["notepad"] == DEEP'
xdotool key Escape; sleep 4
check "9 Esc before the rewrite arrives: nothing is copied later, the earlier text is put back" \
  'not s["visible"] and c["clipboard"] == "PREVIOUS CLIP" and c["notepad"] == DEEP'
stop
unset WORD_DELAY

echo "== auto copy on, with insert as soon as ready"
config '"auto_insert": true'
start
probe "PREVIOUS CLIP"
click_notepad; xdotool key ctrl+a; sleep 0.3; xdotool key ctrl+alt+space; sleep 6
check "10 inserted without Enter, and the rewrite is on the clipboard" \
  'not s["visible"] and c["notepad"] == LIGHT and c["clipboard"] == LIGHT'
stop

echo "== auto copy off: as before version 14"
config '"auto_copy": false'
start
probe "PREVIOUS CLIP"
click_notepad; xdotool key ctrl+a; sleep 0.3; xdotool key ctrl+alt+shift+space; sleep 4
check "11 ready: the rewrite is not copied" \
  's["status"] == "Ready" and s["source"] == LIGHT and s["result"] == DEEP and c["clipboard"] != DEEP'
xdotool key Return; sleep 3
check "12 Enter: inserted, and the earlier clipboard text is back" \
  'not s["visible"] and c["notepad"] == DEEP and c["clipboard"] == "PREVIOUS CLIP"'
click_notepad; xdotool key ctrl+a; sleep 0.3; xdotool key ctrl+alt+space; sleep 4; xdotool key Escape; sleep 2
check "13 Esc: the earlier clipboard text is back" \
  'not s["visible"] and c["notepad"] == DEEP and c["clipboard"] == "PREVIOUS CLIP"'
stop
echo "== harness log"; grep -i "error\|traceback" $E/state.json.log | head
wineserver -k
[ $failed = 0 ] && echo "copy steps ok"
exit $failed

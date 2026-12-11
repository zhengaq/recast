#!/bin/bash
# Under Wine: the pin button. Pinned, the window stays above Notepad; unpinned,
# Notepad covers it, and the hotkey or the tray icon brings it back. The choice
# survives a restart. Argument: "framed" runs with "borderless": false.
set -u
export XDG_RUNTIME_DIR=/run/user/0 WINEPREFIX=/tmp/wineprefix3 WINEDEBUG=-all WINEDLLOVERRIDES="mscoree,mshtml=" DISPLAY=:77
WPY=/tmp/winpy/py/python.exe
E=/tmp/e2e; T='Z:\home\claude\recast-tests'; R='Z:\home\claude\recast'; A='Z:\tmp\e2e\appdata'
S=$E/pinshots-${1:-borderless}
rm -rf $E/appdata $E/state.json $E/state.json.log $S; mkdir -p $E/appdata/Recast $S
[ "${1:-}" = framed ] && echo '{"config_version": 2, "borderless": false, "tray_hint_shown": true}' > $E/appdata/Recast/config.json
printf '\xef\xbb\xbf帮我看看为什么 export button 在 Safari 上没反应' > $E/note.txt
pgrep Xvfb >/dev/null || { Xvfb :77 -screen 0 1280x800x24 >/dev/null 2>&1 & sleep 1; }
pgrep openbox >/dev/null || { openbox >/dev/null 2>&1 & sleep 1; }
pgrep stalonetray >/dev/null || { stalonetray --geometry 4x1+1100+740 --icon-size 32 --slot-size 32 --kludges force_icons_size -bg "#2b2b2b" >/dev/null 2>&1 & sleep 1; }
wine notepad 'Z:\tmp\e2e\note.txt' >/dev/null 2>&1 & sleep 4
start() { rm -f $E/state.json; wine $WPY "$T\\win_harness.py" "$R" "$A" 'Z:\tmp\e2e\state.json' >/dev/null 2>&1 &
  for i in $(seq 60); do [ -f $E/state.json ] && break; sleep 0.5; done; sleep 5; }
state() { python3 -c "import json;d=json.load(open('$E/state.json'));d['front']=d['fg']==d['own'];print({k:d.get(k) for k in ('visible','pinned','topmost','front','status','source','in_settings','focus')})"; }
saved() { python3 -c "import json;print('saved always_on_top =', json.load(open('$E/appdata/Recast/config.json')).get('always_on_top'))"; }
shot() { import -window root $S/$1.png; }
popup_geo() { xdotool search --name '^Recast$' | while read w; do eval $(xdotool getwindowgeometry --shell $w); [ $WIDTH -gt 500 ] && echo "$X $Y $WIDTH $HEIGHT" && break; done; }
# how much of the popup's area still looks like the reference picture (1.0 = all of it showing)
showing() { import -window root $S/now.png; convert $S/now.png -crop ${PW}x${PH}+${PX}+${PY} +repage $S/now-crop.png
  python3 - <<PY
import subprocess
out = subprocess.run(["compare","-metric","AE","-fuzz","4%","$S/ref-crop.png","$S/now-crop.png","null:"],capture_output=True,text=True).stderr.split()[0]
print("popup showing: %.2f" % (1 - float(out) / ($PW*$PH)))
PY
}
ref() { import -window root $S/ref.png; convert $S/ref.png -crop ${PW}x${PH}+${PX}+${PY} +repage $S/ref-crop.png; }
click_notepad() { xdotool mousemove 300 450 click 1; sleep 1; }   # Notepad's text area, below the popup

echo "== 1 pinned (the default): open from Notepad, click Notepad, the popup stays above it"
start
click_notepad; xdotool key ctrl+a; sleep 0.3; xdotool key ctrl+alt+space; sleep 4
read PX PY PW PH < <(popup_geo); echo "popup at $PX,$PY ${PW}x${PH}"
state; shot 1-pinned-open; ref
click_notepad; state; showing; shot 1-pinned-notepad-clicked

echo "== 2 click the pin: no longer topmost, saved; click Notepad and it covers the popup"
xdotool mousemove $((PX+PW/2)) $((PY+PH/2)) click 1; sleep 0.5
touch $E/press_pin; sleep 1; state; saved; shot 2-unpinned; ref
click_notepad; state; showing; shot 2-unpinned-covered

echo "== 3 the hotkey from Notepad brings it back in front with a fresh capture"
xdotool key ctrl+a; sleep 0.3; xdotool key ctrl+alt+space; sleep 4; state; shot 3-hotkey-back
python3 -c "
import json;d=json.load(open('$E/state.json'));assert d['visible'] and d['fg']==d['own'] and 'export button' in d['source'] and d['result'].strip(), d;print('ok: in front, captured, rewritten')"

echo "-- Enter right after the hotkey brought it back: inserted over the selection, window closes"
echo "X keyboard focus: $(xdotool getwindowfocus getwindowname)"
xdotool key Return; sleep 3; state
wine $WPY "$T\\win_probe.py" "$R" 'Z:\tmp\e2e\probe.json' >/dev/null 2>&1; python3 -c "import json;d=json.load(open('$E/probe.json'));print('notepad:', d['notepad'], '| fg notepad:', d['fg_is_notepad'])"
printf '' > /dev/null
echo "== 4 open, cover it again; the tray icon brings it back with its contents kept"
click_notepad; xdotool key ctrl+a; sleep 0.3; xdotool key ctrl+alt+space; sleep 4
click_notepad; state
xdotool mousemove 1116 756 click 1; sleep 1.5; state; shot 4-tray-back
python3 -c "
import json;d=json.load(open('$E/state.json'));assert d['visible'] and d['fg']==d['own'] and 'export button' in d['source'] and d['result'].strip(), d;print('ok: in front, contents kept')"

echo "== 5 Enter still inserts into Notepad"
xdotool key Return; sleep 3
if [ "$(python3 -c "import json;print(json.load(open('$E/state.json'))['visible'])")" = True ]; then
  # Wine leaves X keyboard focus on Notepad when an already-open borderless window is raised: click it first
  echo "(Enter did not reach the window in the emulator: X focus is on '$(xdotool getwindowfocus getwindowname)'; clicking the result box)"
  xdotool mousemove $((PX+300)) $((PY+150)) click 1; sleep 0.5; xdotool key Return; sleep 3
fi
state
wine $WPY "$T\\win_probe.py" "$R" 'Z:\tmp\e2e\probe.json' >/dev/null 2>&1; python3 -c "import json;d=json.load(open('$E/probe.json'));print('notepad:', d['notepad'], '| fg notepad:', d['fg_is_notepad'])"

echo "== 6 quit and start again: still unpinned"
wine $WPY "$T\\win_cli.py" "$R" "$A" --quit 2>/dev/null </dev/null | tr -d '\r'; sleep 2
start; state; saved
click_notepad; xdotool key ctrl+a; sleep 0.3; xdotool key ctrl+alt+space; sleep 4; state
echo "== 7 pin again: topmost returns and Notepad can no longer cover it"
touch $E/press_pin; sleep 1; state; saved; read PX PY PW PH < <(popup_geo); ref
click_notepad; state; showing; shot 7-pinned-again
xdotool mousemove $((PX+PW/2)) $((PY+PH/2)) click 1; sleep 0.5; xdotool key Escape; sleep 1
echo "== harness log"; grep -i "error\|traceback" $E/state.json.log | head
wine $WPY "$T\\win_cli.py" "$R" "$A" --quit 2>/dev/null </dev/null | tr -d '\r'; sleep 1
wineserver -k

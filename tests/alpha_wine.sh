#!/bin/bash
# Under Wine: the four transparency levels. Reads the alpha Windows holds for
# the window, walks the levels with Ctrl+T, inserts while see-through, and
# checks the level survives a restart. A compositor makes the screenshots real.
set -u
export XDG_RUNTIME_DIR=/run/user/0 WINEPREFIX=/tmp/wineprefix3 WINEDEBUG=-all WINEDLLOVERRIDES="mscoree,mshtml=" DISPLAY=:77
WPY=/tmp/winpy/py/python.exe
E=/tmp/e2e; T='Z:\home\claude\recast-tests'; R='Z:\home\claude\recast'; A='Z:\tmp\e2e\appdata'
S=$E/alphashots-${1:-light}
rm -rf $E/appdata $E/state.json $E/state.json.log $S; mkdir -p $E/appdata/Recast $S
echo "{\"config_version\": 2, \"theme\": \"${1:-light}\", \"tray_hint_shown\": true}" > $E/appdata/Recast/config.json
python3 - > $E/note.txt <<'PY'
import sys
sys.stdout.buffer.write(b'\xef\xbb\xbf')
lines = ["帮我看看为什么 export button 在 Safari 上没反应"] + ["Notes behind the window: line %d of the document stays readable through Recast." % i for i in range(2, 28)]
sys.stdout.buffer.write("\r\n".join(lines).encode("utf-8"))
PY
pgrep Xvfb >/dev/null || { Xvfb :77 -screen 0 1280x800x24 >/dev/null 2>&1 & sleep 1; }
pgrep openbox >/dev/null || { openbox >/dev/null 2>&1 & sleep 1; }
pgrep xcompmgr >/dev/null || { xcompmgr >/dev/null 2>&1 & sleep 1; }
wine notepad 'Z:\tmp\e2e\note.txt' >/dev/null 2>&1 & sleep 4
start() { rm -f $E/state.json; wine $WPY "$T\\win_harness.py" "$R" "$A" 'Z:\tmp\e2e\state.json' >/dev/null 2>&1 &
  for i in $(seq 60); do [ -f $E/state.json ] && break; sleep 0.5; done; sleep 5; }
state() { python3 -c "import json;d=json.load(open('$E/state.json'));print({k:d.get(k) for k in ('visible','alpha','see_through','status','topmost')})"; }
want() { python3 -c "
import json;d=json.load(open('$E/state.json'));assert d['alpha']==$1 and d['see_through']==$2, (d['alpha'], d['see_through']);print('ok: alpha $1, level $2')"; }
saved() { python3 -c "import json;print('saved transparency =', json.load(open('$E/appdata/Recast/config.json')).get('transparency'))"; }
shot() { import -window root $S/$1.png; }
click_notepad() { xdotool mousemove 300 500 click 1; sleep 1; }
select_first_line() { xdotool key ctrl+Home; sleep 0.2; xdotool key shift+End; sleep 0.3; }

echo "== 1 default: solid"
start; click_notepad; select_first_line; xdotool key ctrl+alt+space; sleep 4
state; want 255 0; shot 0-none
echo "== 2 Ctrl+T walks the levels: low, medium, high"
xdotool key ctrl+t; sleep 1; state; want 230 1; saved; shot 1-low
xdotool key ctrl+t; sleep 1; state; want 204 2; saved; shot 2-medium
xdotool key ctrl+t; sleep 1; state; want 166 3; saved; shot 3-high
echo "== 3 Enter still inserts while see-through"
xdotool key Return; sleep 3; state
wine $WPY "$T\\win_probe.py" "$R" 'Z:\tmp\e2e\probe.json' >/dev/null 2>&1; python3 -c "import json;d=json.load(open('$E/probe.json'));print('notepad starts:', d['notepad'].splitlines()[0], '| fg notepad:', d['fg_is_notepad'])"
echo "== 4 quit and start again: opens at the kept level"
wine $WPY "$T\\win_cli.py" "$R" "$A" --quit 2>/dev/null </dev/null | tr -d '\r'; sleep 2
start; click_notepad; select_first_line; xdotool key ctrl+alt+space; sleep 4; state; want 166 3
echo "== 5 one more Ctrl+T wraps round to solid"
xdotool key ctrl+t; sleep 1; state; want 255 0; saved
echo "== 6 Settings (taller than the room below the window) moves up to stay on screen"
geo() { xdotool search --name '^Recast$' | while read w; do eval $(xdotool getwindowgeometry --shell $w); [ $WIDTH -gt 500 ] && echo "$X $Y $WIDTH $HEIGHT" && break; done; }
read GX GY GW GH < <(geo); echo "before: top $GY, height $GH"
xdotool mousemove $((GX+GW-60)) $((GY+27)) click 1; sleep 1.5      # the gear
read GX GY GW GH < <(geo); echo "settings: top $GY, height $GH, bottom $((GY+GH)) of 800"
python3 -c "
import json;d=json.load(open('$E/state.json'));assert d['in_settings'], d['status'];assert $GY+$GH <= 800-8, ($GY, $GH);print('ok: Settings open and fully on screen')"   # Wine has no taskbar: all of the screen is free, less the margin
shot 6-settings
xdotool key Escape; sleep 1; xdotool key Escape; sleep 1
grep -i "error\|traceback" $E/state.json.log | head
wine $WPY "$T\\win_cli.py" "$R" "$A" --quit 2>/dev/null </dev/null | tr -d '\r'; sleep 1
wineserver -k; pkill xcompmgr

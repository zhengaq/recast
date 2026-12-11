#!/bin/bash
# End-to-end under Wine: Notepad text -> hotkey -> preview popup -> insert back.
set -u
export XDG_RUNTIME_DIR=/run/user/0 WINEPREFIX=/tmp/wineprefix3 WINEDEBUG=-all WINEDLLOVERRIDES="mscoree,mshtml=" DISPLAY=:77
WPY=/tmp/winpy/py/python.exe
E=/tmp/e2e; T='Z:\home\claude\recast-tests'; R='Z:\home\claude\recast'
rm -rf $E/appdata $E/state.json $E/state.json.log $E/shots; mkdir -p $E/appdata $E/shots
printf '\xef\xbb\xbf帮我看看为什么 export button 在 Safari 上没反应' > $E/note.txt
Xvfb :77 -screen 0 1280x800x24 >/dev/null 2>&1 & XPID=$!
sleep 1
openbox >/dev/null 2>&1 &
sleep 1
wine notepad 'Z:\tmp\e2e\note.txt' >/dev/null 2>&1 &
sleep 4
wine $WPY "$T\\win_harness.py" "$R" 'Z:\tmp\e2e\appdata' 'Z:\tmp\e2e\state.json' >/dev/null 2>&1 &
for i in $(seq 60); do [ -f $E/state.json ] && break; sleep 0.5; done; sleep 5   # wait for the app, then for its welcome window to close
probe() { wine $WPY "$T\\win_probe.py" "$R" 'Z:\tmp\e2e\probe.json' "$@" >/dev/null 2>&1; cat $E/probe.json; echo; }
state() { cat $E/state.json; echo; }
shot() { import -window root $E/shots/$1.png; }
focus_notepad() { # click in the middle of Notepad's text area
  read L TOP RGT BOT < <(python3 -c "import json;r=json.load(open('$E/probe.json'))['rect'];print(*r)")
  xdotool mousemove $(( (L+RGT)/2 )) $(( (TOP+BOT)/2 )) click 1; sleep 0.5; }
echo "== start"; probe "PREVIOUS CLIP"; state
focus_notepad
echo "== 1: select all, light hotkey"
xdotool key ctrl+a; sleep 0.3; xdotool key ctrl+alt+space; sleep 3.5
state; shot 1-popup
xdotool key Return; sleep 3
echo "-- after Enter"; state; probe; shot 1-after
echo "== 2: nothing selected, deep hotkey (grabs the whole box)"
focus_notepad
xdotool key ctrl+alt+shift+space; sleep 3.5
state; shot 2-popup
xdotool key Return; sleep 3
echo "-- after Enter"; state; probe
echo "== 3: hotkey then Tab (switch mode) then Escape leaves text alone"
focus_notepad
xdotool key ctrl+a; sleep 0.3; xdotool key ctrl+alt+space; sleep 3
xdotool key Tab; sleep 3; state
xdotool key Escape; sleep 1.5
echo "-- after Esc"; state; probe
echo "== 4: history holds the rewrites; Ctrl+H lists them; a click brings one back; Enter inserts it"
cat $E/appdata/Recast/history.json | python3 -c "import json,sys;d=json.load(sys.stdin);print(len(d),'entries;',[(e['mode'],e['inserted'],e['result'][:28]) for e in d])"
focus_notepad; xdotool key ctrl+a; xdotool type "zzz"; xdotool key ctrl+alt+space; sleep 3.5
xdotool key ctrl+h; sleep 1; python3 -c "import json;d=json.load(open('$E/state.json'));print({k:d.get(k) for k in ('visible','status','in_history','history')})"; shot 4-history
read WX WY < <(xdotool search --name '^Recast$' | while read w; do eval $(xdotool getwindowgeometry --shell $w); [ $WIDTH -gt 500 ] && echo "$X $Y" && break; done)
xdotool mousemove $((WX+200)) $((WY+250)) click 1; sleep 1; state
xdotool key Return; sleep 3; echo "-- after Enter"; probe
echo "== harness log"; tail -20 $E/state.json.log
wineserver -k; kill $XPID 2>/dev/null

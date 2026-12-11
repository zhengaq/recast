#!/bin/bash
# Under Wine: the tray icon and its menu, pause, a second launch opening the
# running copy, --status, --quit, and the forced stop when Recast hangs.
set -u
export XDG_RUNTIME_DIR=/run/user/0 WINEPREFIX=/tmp/wineprefix3 WINEDEBUG=-all WINEDLLOVERRIDES="mscoree,mshtml=" DISPLAY=:77
WPY=/tmp/winpy/py/python.exe
E=/tmp/e2e; T='Z:\home\claude\recast-tests'; R='Z:\home\claude\recast'; A='Z:\tmp\e2e\appdata'
rm -rf $E/appdata $E/state.json $E/state.json.log $E/hang; mkdir -p $E/appdata $E/shots
printf '\xef\xbb\xbfhello there' > $E/note.txt
Xvfb :77 -screen 0 1280x800x24 >/dev/null 2>&1 & XPID=$!
sleep 1; openbox >/dev/null 2>&1 & sleep 1
# Wine hands its tray icons to whatever tray the desktop has: give it one.
stalonetray --geometry 4x1+1100+740 --icon-size 32 --slot-size 32 --kludges force_icons_size -bg "#2b2b2b" >/dev/null 2>&1 & sleep 1
wine notepad 'Z:\tmp\e2e\note.txt' >/dev/null 2>&1 & sleep 4
start() { rm -f $E/state.json; wine $WPY "$T\\win_harness.py" "$R" "$A" 'Z:\tmp\e2e\state.json' >/dev/null 2>&1 &
  for i in $(seq 60); do [ -f $E/state.json ] && break; sleep 0.5; done; sleep 3; }
cli() { wine $WPY "$T\\win_cli.py" "$R" "$A" "$@" 2>/dev/null </dev/null | tr -d '\r'; }
state() { python3 -c "import json;d=json.load(open('$E/state.json'));print({k:d.get(k) for k in ('visible','status','paused','tray','failed','pid','in_settings','process')})"; }
get() { python3 -c "import json;print(json.load(open('$E/state.json')).get('$1'))"; }
shot() { import -window root $E/shots/$1.png; }
tray_xy() { echo "1116 756"; }   # first slot of the tray host
icons() { xwininfo -root -tree | grep -c '32x32+0+0' ; }

echo "== 1 start: tray icon present, popup dismissed by the harness"
start; state; echo "hint: $(get hint)"
echo "icons in the tray: $(icons)"
shot tray-1-started
echo "pid file: $(cat $E/appdata/Recast/recast.pid)"

echo "== 2 --status"; cli --status

echo "== 3 second launch opens the running copy"
cli; sleep 1.5; state; shot tray-2-second-launch
xdotool key Escape; sleep 1; state

echo "== 4 left click on the icon opens the popup"
read TX TY < <(tray_xy); echo "tray at $TX $TY"
xdotool mousemove $TX $TY click 1; sleep 1.5; state; shot tray-3-left-click
xdotool key Escape; sleep 1

echo "== 5 right click: menu, choose Pause hotkeys (third line of the menu)"
xdotool mousemove $TX $TY click 3; sleep 1.2; shot tray-4-menu
xdotool mousemove 1120 748 click 1; sleep 1.5; state
echo "-- hotkey while paused must do nothing"
xdotool key ctrl+alt+space; sleep 2; state; shot tray-5a-paused-icon
echo "-- un-pause through the menu, hotkey works again"
xdotool mousemove $TX $TY click 3; sleep 1.2; shot tray-5-menu-paused
xdotool mousemove 1120 748 click 1; sleep 1.5; state
xdotool key ctrl+alt+space; sleep 2.5; state; xdotool key Escape; sleep 1

echo "== 6 menu: Settings shows the process line"
xdotool mousemove $TX $TY click 3; sleep 1.2; xdotool mousemove 1105 723 click 1; sleep 2; state; shot tray-6-settings
xdotool key Escape; sleep 0.5; xdotool key Escape; sleep 1

echo "== 6b menu: History opens the history view"
xdotool mousemove $TX $TY click 3; sleep 1.2; shot tray-7-menu-history; xdotool mousemove 1105 707 click 1; sleep 2
python3 -c "import json;d=json.load(open('$E/state.json'));print({k:d.get(k) for k in ('visible','status','in_history','history')})"
xdotool key Escape; sleep 0.5; xdotool key Escape; sleep 1

echo "== 7 --quit asks nicely"
cli --quit; sleep 1; cli --status; ls $E/appdata/Recast/
echo "icons in the tray: $(icons)"

echo "== 8 hung Recast: --quit ends the process"
start; PID=$(get pid); touch $E/hang; sleep 1.5
time cli --quit; cli --status; ls $E/appdata/Recast/; echo "icons in the tray: $(icons)"

echo "== 8b hung Recast: Quit in the tray menu still ends it"
start; touch $E/hang; sleep 1.5
xdotool mousemove $TX $TY click 3; sleep 1.2; xdotool mousemove 1110 789 click 1; sleep 6
cli --status; ls $E/appdata/Recast/; echo "icons in the tray: $(icons)"

echo "== 9 tray thread gone: --quit falls back to the process note"
NO_TRAY=1 start; state; cli --status; cli --quit; sleep 1; cli --status

echo "== 10 a stale note naming some other process is ignored"
NP=$(wine $WPY -c "import ctypes,ctypes.wintypes as w;u=ctypes.windll.user32;h=u.FindWindowW('Notepad',None);p=w.DWORD();u.GetWindowThreadProcessId(h,ctypes.byref(p));print(p.value)" 2>/dev/null </dev/null | tr -d '\r')
echo "{\"pid\": $NP, \"created\": 1, \"exe\": \"x\"}" > $E/appdata/Recast/recast.pid
cli --quit; xdotool search --name "Notepad" | wc -l
echo "== log"; tail -5 $E/state.json.log; cat $E/appdata/Recast/error.log 2>/dev/null
kill $XPID 2>/dev/null; wineserver -k 2>/dev/null

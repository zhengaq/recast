#!/bin/bash
# Under Wine: starting with Windows. The entry in the registry (win_startup.py),
# the switch under the gear, and then the real thing: Wine is asked to run its
# startup entries as Windows does at sign-in, and Recast has to come up with
# its tray icon, no window and working hotkeys.
#   startup_wine.sh <recast folder> [shots folder]
# Fails (exit 1) if any check fails. Run it on its own: it finds Recast by name.
set -u
export XDG_RUNTIME_DIR=/run/user/0 WINEPREFIX=/tmp/wineprefix3 WINEDEBUG=-all WINEDLLOVERRIDES="mscoree,mshtml=" DISPLAY=:77
WPY=/tmp/winpy/py/python.exe
repo=$1; S=${2:-/tmp/startup-shots}
win() { echo "Z:$(echo "$1" | sed 's|/|\\|g')"; }
E=/tmp/e2e; T=$(win $repo/tests); R=$(win $repo); A='Z:\tmp\e2e\appdata'
RUN='HKCU\Software\Microsoft\Windows\CurrentVersion\Run'
OWN=$WINEPREFIX/drive_c/users/$(whoami)/AppData/Roaming/Recast     # where a copy started by Windows keeps its settings
rm -rf $E/appdata $E/state.json $E/state.json.log $E/press_autostart $S "$OWN"; mkdir -p $E/appdata/Recast $S "$OWN"
echo '{"config_version": 2, "tray_hint_shown": true, "updates": "off"}' | tee $E/appdata/Recast/config.json > "$OWN/config.json"
printf '\xef\xbb\xbfhello there' > $E/note.txt
Xvfb :77 -screen 0 1280x800x24 >/dev/null 2>&1 & XPID=$!
sleep 1; openbox >/dev/null 2>&1 & sleep 1
stalonetray --geometry 4x1+1100+740 --icon-size 32 --slot-size 32 --kludges force_icons_size -bg "#2b2b2b" >/dev/null 2>&1 & sleep 1
wine notepad 'Z:\tmp\e2e\note.txt' >/dev/null 2>&1 & sleep 4
start() { rm -f $E/state.json; wine $WPY "$T\\win_harness.py" "$R" "$A" 'Z:\tmp\e2e\state.json' "$@" >/dev/null 2>&1 &
  for i in $(seq 60); do [ -f $E/state.json ] && break; sleep 0.5; done; sleep "${SETTLE:-0.6}"; }
cli() { wine $WPY "$T\\win_cli.py" "$R" "$A" "$@" 2>/dev/null </dev/null | tr -d '\r'; }
entry() { wine reg query "$RUN" /v Recast 2>/dev/null | tr -d '\r' | sed -n 's/.*REG_SZ *//p'; }
icons() { xwininfo -root -tree | grep -c 'explorer.exe.*32x32+0+0'; }   # Wine's icons in the tray host
shown() { tr -d '\r' < $E/state.json.log | grep -c '^dump .* True$' | sed 's/[1-9][0-9]*/yes/'; }   # was the window ever up
windows() { xdotool search --onlyvisible --name '^Recast$' 2>/dev/null | wc -l; }   # Recast windows on screen
shot() { import -window root $S/$1.png; }
failed=0
ok() { if [ "$2" = "$3" ]; then echo "ok    $1"; else echo "FAIL  $1: got '$2', expected '$3'"; failed=1; fi; }
# has <what> <python expression over s, the window's state>
has() { if python3 -c "import json,sys;s=json.load(open('$E/state.json'));sys.exit(0 if eval(sys.argv[1]) else 1)" "$2"
  then echo "ok    $1"; else echo "FAIL  $1"; python3 -c "import json;s=json.load(open('$E/state.json'));print('       ',{k:s[k] for k in ('visible','status','tray','autostart','in_settings','failed','hint')})"; failed=1; fi; }

echo "== the entry itself"
out=$(wine $WPY "$T\\win_startup.py" "$R" </dev/null 2>&1 | cat | tr -d '\r')
ok "win_startup.py" "$(echo "$out" | tail -1)" "startup entry ok"
[ "$(echo "$out" | tail -1)" = "startup entry ok" ] || echo "$out" | tail -15 | sed 's/^/        /'

echo "== the switch under the gear"
start
sleep 2      # the harness closes the welcome window after a moment
has "1 an ordinary start opens its window and says where the switch is" \
  'not s["autostart"] and "turn on \"Start Recast when Windows starts\"" in s["hint"]'
ok "1 the window was shown" "$(shown)" yes
touch $E/press_autostart; sleep 3; shot 1-switched-on
has "2 switched on and saved: Settings closes and says so" \
  's["autostart"] and not s["in_settings"] and s["status"] == "Recast will start with Windows"'
WANT="\"$(win /tmp/winpy/py/pythonw.exe)\" \"$R\\recast.py\" --startup"
ok "2 Windows has the entry" "$(entry | tr 'A-Z' 'a-z')" "$(echo "$WANT" | tr 'A-Z' 'a-z')"
cli --quit >/dev/null; sleep 2
ok "2 Recast has quit" "$(cli --status)" "Recast is not running."

echo "== Windows runs its startup entries, as at sign-in"
boot() { wine wineboot >/dev/null 2>&1 </dev/null; }   # with no option it runs the "Run" entries, as a sign-in does
boot
for i in $(seq 40); do cli --status | grep -q "process" && break; sleep 0.5; done; sleep 6
status=$(cli --status); shot 2-started-by-windows
ok "3 Recast is running" "${status%% (*}" "Recast is running"
ok "3 with no window" "$(windows)" 0
ok "3 and its tray icon" "$(icons)" 1
ok "3 as the Python without a console" "$(pgrep -fc 'pythonw.exe.*recast.py.*--startup')" 1
xdotool mousemove 300 450 click 1; sleep 1; xdotool key ctrl+alt+space; sleep 4; shot 3-hotkey
ok "4 the hotkey opens the window" "$(windows)" 1
xdotool key Escape; sleep 1.5
ok "4 Esc closes it, Recast stays" "$(windows) $(icons)" "0 1"
boot; sleep 6
ok "5 the entry run again while Recast is up: still one copy, no window" \
  "$(windows) $(icons) $(cli --status)" "0 1 $status"
cli --quit >/dev/null; sleep 2
ok "5 it stops like any other start" "$(cli --status) $(icons)" "Recast is not running. 0"
[ -s "$OWN/error.log" ] && { echo "FAIL  error.log of the copy Windows started:"; cat "$OWN/error.log"; failed=1; }

echo "== started that way under the test's eyes"
SETTLE=6 start --startup
has "6 hidden from the first moment, hotkeys on, icon there" \
  'not s["visible"] and s["tray"] and s["failed"] == [] and s["autostart"]'
ok "6 nothing was ever shown" "$(shown)" 0
xdotool mousemove 1116 756 click 1; sleep 2
has "7 a click on the icon opens the window, without the line about the switch" \
  's["visible"] and "when Windows starts" not in s["hint"]'
ok "7 one window on screen" "$(windows)" 1
sleep 1; touch $E/press_autostart; sleep 3
has "8 switched off under the gear" 'not s["autostart"] and s["status"] == "Recast will no longer start with Windows"'
ok "8 the entry is gone" "$(entry)" ""
cli --quit >/dev/null; sleep 2

echo "== no tray icon to be had"
NO_TRAY=1 SETTLE=8 start --startup
has "9 it waits for the taskbar first" 'not s["visible"] and not s["tray"]'
sleep 62
has "9 then opens its window, so it never runs unseen" 's["visible"] and s["status"] == "Running"'
cli --quit >/dev/null; sleep 2

echo "== log"; cat $E/appdata/Recast/error.log 2>/dev/null
wine reg delete "$RUN" /v Recast /f >/dev/null 2>&1
rm -rf "$OWN"
kill $XPID 2>/dev/null; wineserver -k 2>/dev/null
exit $failed

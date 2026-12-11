#!/bin/bash
# End-to-end under Wine with the REAL Claude Code backend talking to the
# stand-in CLI (a claude.cmd on PATH): account check at startup, a rewrite
# while signed out, sign-in from the popup's button, then the rewrite lands
# in Notepad. Needs /tmp/wincc/claude.cmd + fake.py (see fake-claude/).
set -u
export XDG_RUNTIME_DIR=/run/user/0 WINEPREFIX=/tmp/wineprefix3 WINEDEBUG=-all WINEDLLOVERRIDES="mscoree,mshtml=" DISPLAY=:77
export WINEPATH='Z:\tmp\wincc' FAKE_AUTH_FILE='Z:\tmp\wincc\auth.json' REAL_BACKEND=1 FAKE_LOGIN_SECONDS=2
WPY=/tmp/winpy/py/python.exe
E=/tmp/e2e; T='Z:\home\claude\recast-tests'; R='Z:\home\claude\recast'
rm -rf $E/appdata $E/state.json $E/state.json.log; mkdir -p $E/appdata
echo '{"loggedIn": false}' > /tmp/wincc/auth.json
printf '\xef\xbb\xbf帮我看看这个' > $E/note.txt
Xvfb :77 -screen 0 1280x800x24 >/dev/null 2>&1 & XPID=$!
sleep 1; openbox >/dev/null 2>&1 & sleep 1
wine notepad 'Z:\tmp\e2e\note.txt' >/dev/null 2>&1 & sleep 4
wine $WPY "$T\\win_harness.py" "$R" 'Z:\tmp\e2e\appdata' 'Z:\tmp\e2e\state.json' >/dev/null 2>&1 & sleep 7
probe() { wine $WPY "$T\\win_probe.py" "$R" 'Z:\tmp\e2e\probe.json' "$@" >/dev/null 2>&1; cat $E/probe.json; echo; }
state() { python3 -c "import json;d=json.load(open('$E/state.json'));print({k:d[k] for k in ('visible','status','result','busy')}, '| notes:', d.get('notes'), '| action:', d.get('note_action'), '| account:', d.get('account'))"; }
focus_notepad() { read L TOP RGT BOT < <(python3 -c "import json;r=json.load(open('$E/probe.json'))['rect'];print(*r)"); xdotool mousemove $(( (L+RGT)/2 )) $(( (TOP+BOT)/2 )) click 1; sleep 0.5; }
echo "== after start (signed out)"; probe "PREVIOUS CLIP" >/dev/null; state
focus_notepad
echo "== hotkey while signed out"
xdotool key ctrl+a; sleep 0.3; xdotool key ctrl+alt+space; sleep 5; state
import -window root $E/shots/real-1-sign-in-needed.png
echo "== click the sign-in button (harness presses it)"
touch $E/press_sign_in; sleep 1.5; state
import -window root $E/shots/real-2-signing-in.png
sleep 9; echo "== after the sign-in window closed"; state
import -window root $E/shots/real-3-after.png
xdotool key Return; sleep 3
echo "== after Enter"; state; probe
kill $XPID 2>/dev/null; wineserver -k 2>/dev/null

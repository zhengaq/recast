#!/bin/bash
# Voice input end to end under Wine: a virtual microphone plays real speech
# clips, Recast records them with the Windows wave API, the local model
# transcribes, and the (stand-in) rewrite is inserted into Notepad.
# Needs: pulseaudio, the Windows wheels of sherpa-onnx in /tmp/winpkgs, the
# unpacked models in /tmp/vt/Recast/voice/models (test_voice.py makes them),
# and clips in /tmp/voice-assets. Arg 1: voice model (fast or accurate).
set -u
MODEL=${1:-fast}
export XDG_RUNTIME_DIR=/run/user/0 WINEPREFIX=/tmp/wineprefix3 WINEDEBUG=-all WINEDLLOVERRIDES="mscoree,mshtml=" DISPLAY=:77
WPY=/tmp/winpy/py/python.exe
E=/tmp/e2e; T='Z:\home\claude\recast-tests'; R='Z:\home\claude\recast'; A='Z:\tmp\e2e\appdata'
rm -rf $E/appdata $E/state.json $E/state.json.log $E/local; mkdir -p $E/appdata/Recast $E/shots $E/local/Recast/voice
echo "{\"voice_model\": \"$MODEL\", \"config_version\": 2, \"tray_hint_shown\": true}" > $E/appdata/Recast/config.json
printf '\xef\xbb\xbf' > $E/note.txt
pulseaudio --check 2>/dev/null || pulseaudio -D --exit-idle-time=-1 --disallow-exit 2>/dev/null
sleep 1; pactl list short sinks | grep -q vmic || pactl load-module module-null-sink sink_name=vmic >/dev/null
pactl set-default-sink vmic; pactl set-default-source vmic.monitor
say() { paplay --device=vmic /tmp/voice-assets/$1.wav; }
Xvfb :77 -screen 0 1280x800x24 >/dev/null 2>&1 & XPID=$!
sleep 1; openbox >/dev/null 2>&1 & sleep 1
wine notepad 'Z:\tmp\e2e\note.txt' >/dev/null 2>&1 & sleep 4
# This sandbox's CPU has AMX, which the larger model's maths library uses. Linux
# only allows it to processes that ask, and Wine never asks, so a preloaded
# stub asks for it (gcc -shared -fPIC -o /tmp/amx.so amx.c). Real Windows needs none of this.
[ -f /tmp/amx.so ] && export LD_PRELOAD=/tmp/amx.so
start() { rm -f $E/state.json; VOICE_LOCAL='Z:\tmp\e2e\local' wine $WPY "$T\\win_harness.py" "$R" "$A" 'Z:\tmp\e2e\state.json' >/dev/null 2>&1 &
  for i in $(seq 60); do [ -f $E/state.json ] && break; sleep 0.5; done; sleep 3; }
probe() { wine $WPY "$T\\win_probe.py" "$R" 'Z:\tmp\e2e\probe.json' "$@" >/dev/null 2>&1; python3 -c "import json;d=json.load(open('$E/probe.json'));print('notepad:',repr(d['notepad']),'| clipboard:',repr(d['clipboard']))"; }
state() { python3 -c "import json;d=json.load(open('$E/state.json'));print({k:d.get(k) for k in ('visible','status','listening','transcribing','dictated','source','result','note_action')});n=d.get('notes');print('   notes:',n) if n else None"; }
get() { python3 -c "import json;print(json.load(open('$E/state.json')).get('$1'))"; }
wait_for() { for i in $(seq ${3:-80}); do [ "$(get $1)" = "$2" ] && return 0; sleep 0.25; done; echo "!! timed out waiting for $1=$2"; return 1; }
focus_notepad() { xdotool mousemove 380 300 click 1; sleep 0.5; }
shot() { import -window root $E/shots/$1.png; }

echo "== 0 no speech model yet: the voice hotkey offers the one-time setup"
start; focus_notepad; xdotool key ctrl+alt+d; sleep 1.5; state; shot voice-0-setup-offer
xdotool key Escape; sleep 1
wine $WPY "$T\\win_cli.py" "$R" "$A" --quit </dev/null 2>/dev/null | tr -d '\r'; sleep 1

echo "== stage the library and the models, as setup would leave them"
mkdir -p $E/local/Recast/voice/models; cp -r /tmp/winpkgs $E/local/Recast/voice/packages
echo -n "sherpa-onnx==2.0.3" > $E/local/Recast/voice/packages/ready.txt
ln -s /tmp/vt/Recast/voice/models/fast /tmp/vt/Recast/voice/models/accurate $E/local/Recast/voice/models/
start; probe "PREVIOUS CLIP" >/dev/null; focus_notepad

echo "== 1 tap the hotkey, speak mixed Chinese and English, Enter, Enter"
xdotool key ctrl+alt+d; sleep 1.2; state
say mixed & SP=$!; sleep 4; shot voice-1-listening; echo "level while speaking: $(get level)"; wait $SP; sleep 0.6
xdotool key Return; sleep 0.4; state
wait_for status Ready 160; state; shot voice-2-heard
echo "sent to Claude starts with: $(get last_user | head -c 60 | tr '\n' ' ')"
xdotool key Return; sleep 3; probe

echo "== 2 hold the hotkey while speaking Chinese, release: no Enter needed to finish"
focus_notepad; xdotool key ctrl+a; xdotool key Delete
xdotool keydown ctrl+alt+d; sleep 1.2; state
say zh; sleep 0.5; xdotool keyup d; xdotool keyup alt; xdotool keyup ctrl; sleep 0.5; state
wait_for status Ready 160; state
xdotool key Escape; sleep 1

echo "== 3 silence: says so, sends nothing"
focus_notepad; xdotool key ctrl+alt+d; sleep 3; xdotool key Return; sleep 0.3; wait_for transcribing False 80; state
xdotool key Escape; sleep 1

echo "== 4 Esc while listening cancels the recording and keeps the window"
focus_notepad; xdotool key ctrl+alt+d; sleep 1; say en & SP=$!; sleep 2; xdotool key Escape; sleep 1; state; wait $SP
xdotool key Escape; sleep 1; state

echo "== 5 the microphone button / Ctrl+M inside the popup adds to what is typed"
focus_notepad; xdotool key ctrl+alt+space; sleep 2; xdotool type "Note: "; xdotool key ctrl+m; sleep 1.2; state
say en; sleep 0.5; xdotool key Return; wait_for status Ready 160; state
xdotool key Escape; sleep 1
echo "== log"; grep -v "^dump\|^hotkey\|^hide\|^insert" $E/state.json.log | tail -8; cat $E/appdata/Recast/error.log 2>/dev/null
wine $WPY "$T\\win_cli.py" "$R" "$A" --quit </dev/null 2>/dev/null | tr -d '\r'
kill $XPID 2>/dev/null; wineserver -k 2>/dev/null

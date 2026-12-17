#!/bin/bash
# The update, start to finish, on the Windows code path under Wine: the tray
# icon, the single-instance lock handed from the old version to the new one,
# pythonw.exe, and the forced stop of a new version that never says it is up.
#
#   update_wine.sh <recast folder> good|crash|hang|ask|fresh [shots folder]
#
# Needs wine, xdotool, openbox, stalonetray, imagemagick and a Windows Python
# (uv python install cpython-3.12-windows-x86_64-none), linked as /tmp/winpy/py.
set -u
export XDG_RUNTIME_DIR=/run/user/0 WINEPREFIX=/tmp/wineprefix-update WINEDEBUG=${WINEDEBUG:--all} WINEDLLOVERRIDES="mscoree,mshtml=" DISPLAY=:91
mkdir -p $XDG_RUNTIME_DIR
Xvfb :91 -screen 0 1280x800x24 >/dev/null 2>&1 & XPID=$!
sleep 1; openbox >/dev/null 2>&1 & sleep 1
# Wine hands its tray icons to whatever tray the desktop has: give it one.
stalonetray --geometry 4x1+1100+740 --icon-size 32 --slot-size 32 --kludges force_icons_size -bg "#2b2b2b" >/dev/null 2>&1 & sleep 1
wineboot -i >/dev/null 2>&1
export RECAST_PYTHON="wine /tmp/winpy/py/python.exe"
/usr/bin/python3.12 "$1/tests/update_e2e.py" "$1" "/tmp/upd-wine-$2" "$2" ${3:-}
CODE=$?
wineserver -k >/dev/null 2>&1
kill $XPID 2>/dev/null
exit $CODE

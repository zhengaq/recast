#!/bin/bash
# Runs update_e2e.py on a private display.  update_linux.sh <recast folder> <scenario> [shots]
export DISPLAY=:77
Xvfb :77 -screen 0 1280x800x24 >/dev/null 2>&1 &
XV=$!
sleep 1
openbox >/dev/null 2>&1 &
sleep 1
/usr/bin/python3.12 "$1/tests/update_e2e.py" "$1" "/tmp/upd-e2e-$2" "$2" $3
CODE=$?
kill $XV 2>/dev/null
exit $CODE

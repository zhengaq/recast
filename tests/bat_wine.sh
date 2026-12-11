#!/bin/bash
# "Start Recast.bat" under Wine: every way it can find, install or miss Python.
# Uses a stub recast.py that records which Python ran it, and a stand-in winget.
# Stage real COPIES of the Windows Python, never symlinks: Wine's `move`
# follows a symlink and the cleanup then deletes the original.
export XDG_RUNTIME_DIR=/run/user/0 WINEPREFIX=/tmp/wineprefix3 WINEDEBUG=-all WINEDLLOVERRIDES="mscoree,mshtml="
WINPY=/tmp/winpy/py; BAT="${1:-/home/claude/recast/Start Recast.bat}"
B=/tmp/battest; L=$WINEPREFIX/drive_c/users/root/AppData/Local
rm -rf $B; mkdir -p $B/app $B/bin-winget $B/bin-python $B/out; cp "$BAT" "$(dirname "$BAT")/Stop Recast.bat" $B/app/
cat > $B/app/recast.py <<'PY'
import sys, tkinter
if "--needs-sdk" in sys.argv: sys.exit(0)
open(r"Z:\tmp\battest\out\ran.txt", "w").write(sys.executable + " | " + " ".join(sys.argv[1:]))
if "--quit" in sys.argv: print("[stub] Recast has quit.")
PY
printf '@echo off\r\n"Z:\\tmp\\winpy\\py\\python.exe" %%*\r\n' > $B/bin-python/python.cmd
printf '@echo off\r\nif "%%1"=="--version" exit /b 0\r\necho [stand-in winget] %%*\r\necho %%* >> Z:\\tmp\\battest\\out\\winget.txt\r\nif "%%FAKE_WINGET_FAILS%%"=="1" exit /b 1\r\nif "%%FAKE_WINGET_NO_USER_SCOPE%%"=="1" if "%%5"=="--scope" exit /b 1\r\nmkdir "%%LOCALAPPDATA%%\\Programs\\Python" 2>nul\r\nmove Z:\\tmp\\battest\\stage\\Python313 "%%LOCALAPPDATA%%\\Programs\\Python\\Python313" >nul\r\nexit /b 0\r\n' > $B/bin-winget/winget.cmd
run() { # name, PATH additions, stdin text, extra env
  rm -rf $B/out/* $L/Programs/Python $B/stage; mkdir -p $B/stage; cp -r $WINPY/ $B/stage/Python313
  [ -n "${PRE:-}" ] && { mkdir -p $L/Programs/Python; mv $B/stage/Python313 $L/Programs/Python/Python312; }
  echo "=== $1"
  ( printf "$3"; sleep 1 ) | env WINEPATH="$2" $4 wine cmd /c "Z:\\tmp\\battest\\app\\${SCRIPT:-Start} Recast.bat" 2>&1 | tr -d '\r' | grep -v "^$" | cut -c1-110
  echo "--- exit=${PIPESTATUS[1]} ran: $(cat $B/out/ran.txt 2>/dev/null) | winget calls: $(cat $B/out/winget.txt 2>/dev/null | wc -l)"
}
run "A: python on PATH (as a script shim)" 'Z:\tmp\battest\bin-python' ""
PRE=1 run "B: not on PATH, already in the per-user folder" '' ""
run "C: no python, winget installs it (answer Enter)" 'Z:\tmp\battest\bin-winget' "\n"
run "C2: winget refuses --scope user" 'Z:\tmp\battest\bin-winget' "y\n" FAKE_WINGET_NO_USER_SCOPE=1
run "D: no python, no winget" '' ""
run "E: answer no" 'Z:\tmp\battest\bin-winget' "n\n"
run "F: winget fails" 'Z:\tmp\battest\bin-winget' "Y\n" FAKE_WINGET_FAILS=1
SCRIPT=Stop run "G: Stop Recast.bat, python on PATH" 'Z:\tmp\battest\bin-python' "\n"
SCRIPT=Stop run "H: Stop Recast.bat, no python: must not offer to install" 'Z:\tmp\battest\bin-winget' "\n"
echo "=== I: Start Recast.bat --status passes the flag through"
( sleep 1 ) | env WINEPATH='Z:\tmp\battest\bin-python' wine cmd /c 'Z:\tmp\battest\app\Start Recast.bat' --status >/dev/null 2>&1; echo "--- ran: $(cat $B/out/ran.txt 2>/dev/null)"
rm -rf $L/Programs/Python $B/stage

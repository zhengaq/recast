#!/bin/bash
# Under Wine: fit_screens.py on the Windows path, where the free part of the
# screen comes from Windows (MonitorFromWindow, GetMonitorInfo) and the display
# scaling from its DPI setting.   fit_wine.sh <recast folder> ["WIDTHxHEIGHT SCALING%" ...]
set -u
export XDG_RUNTIME_DIR=/run/user/0 WINEPREFIX=/tmp/wineprefix3 WINEDEBUG=-all WINEDLLOVERRIDES="mscoree,mshtml=" DISPLAY=:76
WPY=/tmp/winpy/py/python.exe
repo=$1; shift
screens=("$@")
[ ${#screens[@]} -eq 0 ] && screens=("1366x768 100" "1920x1080 150" "1920x1080 175" "2560x1440 100")
win() { echo "Z:$(echo "$1" | sed 's|/|\\|g')"; }
failed=0
for screen in "${screens[@]}"; do
  set -- $screen
  name="$1@$2"; E=/tmp/fit-wine/$name
  rm -rf $E; mkdir -p $E/appdata $E/shots
  Xvfb $DISPLAY -screen 0 "$1x24" >/dev/null 2>&1 &
  XV=$!
  sleep 1
  openbox >/dev/null 2>&1 &
  OB=$!
  sleep 0.5
  # Windows' display scaling: 96 dots per inch is 100%
  wine reg add 'HKCU\Control Panel\Desktop' /v LogPixels /t REG_DWORD /d $(( $2 * 96 / 100 )) /f >/dev/null 2>&1
  wineserver -w
  FIT_SHOTS=$E/shots FIT_LOG="$(win $E/log.txt)" timeout 240 wine $WPY "$(win $repo/tests/fit_screens.py)" "$(win $repo)" \
      "$(win $E/appdata)" "$(win $E/shots)" ${THEME:-dark} </dev/null 2>&1 | cat >/dev/null
  if grep -q "fit steps ok" $E/log.txt 2>/dev/null; then
    echo "ok    $name   $(grep -m1 'scale' $E/log.txt | sed 's/  */ /g')"
    grep "Windows gives" $E/log.txt | sed 's/^ */        /'
    [ -n "${VERBOSE:-}" ] && sed 's/^/        /' $E/log.txt
  else
    echo "FAIL  $name"; tail -25 $E/log.txt 2>/dev/null | sed 's/^/        /'; failed=1
  fi
  wineserver -k 2>/dev/null
  kill $OB $XV 2>/dev/null; wait $OB $XV 2>/dev/null
done
wine reg add 'HKCU\Control Panel\Desktop' /v LogPixels /t REG_DWORD /d 96 /f >/dev/null 2>&1
exit $failed

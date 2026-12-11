#!/bin/bash
# Runs fit_screens.py once for each screen: a resolution and a display scaling.
#   fit_linux.sh <recast folder> [shots folder] ["WIDTHxHEIGHT SCALING%" ...]
# With no screens named it runs the whole list, from a 1024x768 monitor to 4K.
repo=$1; shots=${2:-/tmp/fit-shots}; shift 2 2>/dev/null
screens=("$@")
[ ${#screens[@]} -eq 0 ] && screens=(
  "1024x768 100" "1366x768 100" "1280x720 125" "1366x768 150"
  "1920x1080 100" "1920x1080 125" "1920x1080 150" "1920x1080 175" "1920x1080 200"
  "1920x1200 150" "2560x1440 100" "2560x1600 200" "2880x1800 225"
  "3840x2160 100" "3840x2160 150" "3840x2160 200" "3440x1440 100")
export DISPLAY=:79
failed=0
for screen in "${screens[@]}"; do
  set -- $screen
  name="$1@$2"
  mkdir -p "$shots/$name"; scratch=$(mktemp -d)
  Xvfb $DISPLAY -screen 0 "$1x24" -dpi $(( $2 * 96 / 100 )) >/dev/null 2>&1 &
  XV=$!
  sleep 1
  openbox >/dev/null 2>&1 &
  OB=$!
  sleep 0.5
  if out=$(timeout 180 /usr/bin/python3.12 "$repo/tests/fit_screens.py" "$repo" "$scratch" "$shots/$name" $THEME 2>&1) \
      && echo "$out" | grep -q "fit steps ok"; then
    echo "ok    $name"
    [ -n "$VERBOSE" ] && echo "$out" | sed 's/^/        /'
  else
    echo "FAIL  $name"; echo "$out" | tail -25 | sed 's/^/        /'; failed=1
  fi
  kill $OB $XV 2>/dev/null; wait $OB $XV 2>/dev/null
  rm -rf "$scratch"
done
exit $failed

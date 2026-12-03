#!/bin/sh
set -eu

workdir=$(mktemp -d)
trap 'rm -rf "$workdir"' EXIT
cd "$workdir"

printf '%s\n' 'print("pywine-smoke-ok")' > smoke.py
timeout --kill-after=5s 200s xvfb-run -a sh -eu -c '
  trap "wineserver -k" EXIT
  wine "C:\Python\python.exe" -m PyInstaller --noconfirm --onefile --noupx smoke.py
  test -s dist/smoke.exe
  wine ./dist/smoke.exe > output.txt
'
tr -d '\r' < output.txt | grep -Fx pywine-smoke-ok

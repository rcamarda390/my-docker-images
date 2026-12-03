#!/bin/sh
set -eu

workdir=$(mktemp -d)
trap 'rm -rf "$workdir"' EXIT
cd "$workdir"

printf '%s\n' 'print("pywine-smoke-ok")' > smoke.py
# WineHQ requires libasound2-plugins, which brings in libavcodec, libavutil and libswresample.
for package in weston libweston-14-0 xwayland-run xwayland libwinpr3-3 libfreerdp3-3 libfreerdp-server3-3 \
  libavfilter10 libavformat61 libpostproc58 libswscale8; do
  if dpkg-query -W -f='${db:Status-Status}\n' "$package" "$package:i386" 2>/dev/null | grep -qx installed; then
    echo "Unexpected runtime package: $package" >&2
    exit 1
  fi
done
timeout --kill-after=5s 200s wlwine-run sh -eu -c '
  trap "wineserver -k" EXIT
  wine "C:\Python\python.exe" -m PyInstaller --noconfirm --onefile --noupx smoke.py
  test -s dist/smoke.exe
  wine ./dist/smoke.exe > output.txt
'
tr -d '\r' < output.txt | grep -Fx pywine-smoke-ok

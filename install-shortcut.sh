#!/bin/sh
set -eu
base=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
test -x "$base/k47sum070"
test -f "$base/k47sum070.png"
# Restrict path characters to avoid desktop-entry escaping ambiguity.
case "$base" in *[!a-zA-Z0-9_./\ -]*) echo 'Extraé MOSI en una ruta simple (letras ASCII, espacios, números, guiones).' >&2; exit 1;; esac
apps="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
mkdir -p "$apps"
cat > "$apps/k47sum070-public.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=K47SUM070 — MOSI PUBLIC
Comment=MOSI ASSIST 4.0 Public Preview
Exec="$base/k47sum070"
Icon=$base/k47sum070.png
Terminal=false
Categories=Utility;
StartupNotify=true
EOF
printf '%s\n' 'Acceso K47SUM070 PUBLIC creado en el menú de aplicaciones.'

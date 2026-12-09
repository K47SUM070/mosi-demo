#!/bin/bash
# MOSI ASSIST 4.0 PUBLIC DEMO - Linux Launcher

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
EXE_PATH="$SCRIPT_DIR/dist/MOSI-DEMO"
FALLBACK_PATH="$SCRIPT_DIR/MOSI-DEMO"

# Export QT platform for headless environments if needed
export QT_QPA_PLATFORM="${QT_QPA_PLATFORM:-xcb}"

if [[ -x "$EXE_PATH" ]]; then
    exec "$EXE_PATH" "$@"
elif [[ -x "$FALLBACK_PATH" ]]; then
    exec "$FALLBACK_PATH" "$@"
else
    echo "Error: MOSI-DEMO executable not found." >&2
    echo "Please run this script from the extracted package directory." >&2
    exit 1
fi
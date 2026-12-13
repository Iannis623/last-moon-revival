#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(realpath "$0")")"
umask 077
export QT_QPA_PLATFORM=xcb QT_SCALE_FACTOR=1 QT_ENABLE_HIGHDPI_SCALING=0
export PYTHONDONTWRITEBYTECODE=1
: "${DISPLAY:?Last Moon requires X11 or XWayland}"
exec python3 online/play.py

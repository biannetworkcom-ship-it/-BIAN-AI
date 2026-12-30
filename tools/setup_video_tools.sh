#!/usr/bin/env bash
# BIAN video toolchain setup for fresh cloud sessions (idempotent).
# HyperFrames (Apache-2.0): HTML + GSAP -> MP4. Remotion 4 (free license: org of up to 3 people).
set -e
command -v hyperframes >/dev/null || npm i -g hyperframes@0.10.82 >/dev/null 2>&1
T=${BIAN_VTOOLS:-/tmp/bian-vtools}
mkdir -p "$T" && cd "$T"
[ -f package.json ] || npm init -y >/dev/null
[ -d node_modules/gsap ] || npm i gsap@3.15.0 @fontsource/cairo remotion@4.0.552 @remotion/cli@4.0.552 react@19 react-dom@19 >/dev/null 2>&1
pip install --break-system-packages -q faster-whisper 2>/dev/null || true
echo "VTOOLS_READY $T  (gsap: $T/node_modules/gsap/dist/gsap.min.js, cairo: $T/node_modules/@fontsource/cairo/files)"
echo "Remotion: use --browser-executable=$(command -v google-chrome || command -v chromium)"

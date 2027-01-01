#!/usr/bin/env bash
# BIAN Reel v3 (HyperFrames, approved Jan 2027): media/ID/reel.mp4 and reel_tt.mp4 from posts/ID.json.
# Hook number from frame 1 -> one scene per content slide -> CTA -> follow-our-channels -> 3D logo outro.
# Audio is original (synthesized pad + SFX). No third-party music (Content ID risk).
# Usage: bash tools/hf_reel.sh ID      Prints MUSIC=original and REEL_DONE on success.
set -e
REPO=$(cd "$(dirname "$0")/.." && pwd); ID="$1"; W=/tmp/bian_hf/$ID; OUT="$REPO/media/$ID"
mkdir -p "$OUT"; rm -rf "$W"
command -v hyperframes >/dev/null || npm i -g hyperframes@0.10.82 >/dev/null 2>&1
python3 -c "import soundfile, scipy" 2>/dev/null || pip install --break-system-packages -q soundfile scipy
python3 "$REPO/tools/hf/build_hf.py" "$REPO/posts/$ID.json" "$W"
cp "$REPO/tools/hf/hyperframes.json" "$W/"
cd "$W" && timeout 900 hyperframes render -o "$W/out.mp4" -q delivery -w 2 >/tmp/hf_render_$ID.log 2>&1 || { tail -20 /tmp/hf_render_$ID.log; exit 1; }
ffmpeg -y -v error -i "$W/out.mp4" -c:v copy -af "loudnorm=I=-16:TP=-1.5" -c:a aac -b:a 160k -movflags +faststart "$OUT/reel_tt.mp4"
cp "$OUT/reel_tt.mp4" "$OUT/reel.mp4"
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT/reel.mp4")
rm -rf "$W"
echo "MUSIC=original"
echo "REEL_DONE media/$ID/reel.mp4 ${D}s $(du -h "$OUT/reel.mp4" | cut -f1)"

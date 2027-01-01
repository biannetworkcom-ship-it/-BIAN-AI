#!/usr/bin/env bash
# BIAN Reel v3 (HyperFrames, approved Jan 2027): media/ID/reel.mp4 and reel_tt.mp4 from posts/ID.json.
# Hook number from frame 1 -> one scene per content slide -> CTA -> follow-our-channels -> 3D logo outro.
# Audio: original SFX + one of BIAN's 5 original tracks (music/original, approved Jan 1 2027).
# Track: posts/ID.json field "music" (thiqa|numow|tarkeez|amal|injaz), else env MUSIC_TRACK, else rotate by day.
# NO_MUSIC=1 keeps SFX only. Never use third-party music (Content ID risk).
# Usage: bash tools/hf_reel.sh ID      Prints MUSIC=<track> and REEL_DONE on success.
set -e
REPO=$(cd "$(dirname "$0")/.." && pwd); ID="$1"; W=/tmp/bian_hf/$ID; OUT="$REPO/media/$ID"
mkdir -p "$OUT"; rm -rf "$W"
command -v hyperframes >/dev/null || npm i -g hyperframes@0.10.82 >/dev/null 2>&1
python3 -c "import soundfile, scipy" 2>/dev/null || pip install --break-system-packages -q soundfile scipy
python3 "$REPO/tools/hf/build_hf.py" "$REPO/posts/$ID.json" "$W"
cp "$REPO/tools/hf/hyperframes.json" "$W/"
cd "$W" && timeout 900 hyperframes render -o "$W/out.mp4" -q delivery -w 2 >/tmp/hf_render_$ID.log 2>&1 || { tail -20 /tmp/hf_render_$ID.log; exit 1; }
TR=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1])).get('music',''))" "$REPO/posts/$ID.json" 2>/dev/null || true)
[ -z "$TR" ] && TR="${MUSIC_TRACK:-}"
if [ -z "$TR" ]; then L=(thiqa numow tarkeez amal injaz); TR=${L[$(( 10#$(date +%j) % 5 ))]}; fi
MF=$(ls "$REPO"/music/original/*_"$TR".mp3 2>/dev/null | head -1)
VD=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$W/out.mp4")
if [ -n "$MF" ] && [ -z "$NO_MUSIC" ]; then
  FO=$(python3 -c "print(max(0,$VD-3))")
  ffmpeg -y -v error -i "$W/out.mp4" -stream_loop -1 -i "$MF" -filter_complex \
   "[1:a]atrim=0:$VD,asetpts=N/SR/TB,volume=0.30,afade=t=in:d=0.8,afade=t=out:st=$FO:d=3[m];[0:a][m]amix=inputs=2:normalize=0:duration=first,loudnorm=I=-16:TP=-1.5[a]" \
   -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 160k -movflags +faststart "$OUT/reel_tt.mp4"
else
  TR=original
  ffmpeg -y -v error -i "$W/out.mp4" -c:v copy -af "loudnorm=I=-16:TP=-1.5" -c:a aac -b:a 160k -movflags +faststart "$OUT/reel_tt.mp4"
fi
cp "$OUT/reel_tt.mp4" "$OUT/reel.mp4"
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT/reel.mp4")
rm -rf "$W"
echo "MUSIC=$TR"
echo "REEL_DONE media/$ID/reel.mp4 ${D}s $(du -h "$OUT/reel.mp4" | cut -f1)"

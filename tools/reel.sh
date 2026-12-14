#!/usr/bin/env bash
# BIAN motion Reel v2 (~15 s): media/POST_ID/reel.mp4 and reel_tt.mp4 (same cut; hook = cover, readable from frame 1).
# Optional hook "proof" in posts/POST_ID.json drives the hook visual (bars | number | list); see tools/motion/template.html.
# Usage: bash tools/reel.sh POST_ID      (needs media/POST_ID/1.jpg from tools/build.py)
# Background music (tracks by lnplusmusic, Pixabay, loudness-normalised to -18 LUFS in music/):
#   MUSIC=<name> picks one (educational|advertising|acoustic|family|cinematic); NO_MUSIC=1 skips.
#   Default rotation by weekday of POST_ID: Sun educational, Tue advertising, Thu acoustic, other days family.
#   cinematic is reserved for episode teasers / long-video promos (pass MUSIC=cinematic).
# Prints REEL_DONE on success.
set -e
REPO=$(cd "$(dirname "$0")/.." && pwd)
ID="$1"; WORK=/tmp/bian_reel/$ID; mkdir -p "$WORK"
OUT="$REPO/media/$ID"; mkdir -p "$OUT"
NODE_PATH=$(npm root -g) node "$REPO/tools/motion/render.cjs" "$REPO/posts/$ID.json" "$WORK" frames 30
python3 "$REPO/tools/motion/sfx.py" "$WORK/timeline.json" "$WORK/sfx.wav" >/dev/null
AUDIO="$WORK/sfx.wav"
if [ -z "$MUSIC" ]; then
  DOW=$(date -d "${ID:0:10}" +%u 2>/dev/null || echo 0)
  case "$DOW" in 7) MUSIC=educational;; 2) MUSIC=advertising;; 4) MUSIC=acoustic;; *) MUSIC=family;; esac
fi
MUS="$REPO/music/$MUSIC.mp3"
if [ -s "$MUS" ] && [ "${NO_MUSIC:-0}" != 1 ]; then
  D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$WORK/sfx.wav")
  FO=$(python3 -c "print(max(0.0, $D - 1.8))")
  ffmpeg -y -v error -i "$WORK/sfx.wav" -stream_loop -1 -i "$MUS" -filter_complex \
    "[1:a]atrim=0:$D,asetpts=N/SR/TB,aresample=44100,aformat=channel_layouts=stereo,volume=${MUSIC_VOL:-0.8},afade=t=in:d=0.6,afade=t=out:st=$FO:d=1.8[m];[0:a]aresample=44100,aformat=channel_layouts=stereo,volume=0.7[s];[m][s]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.9[o]" \
    -map "[o]" "$WORK/mix.wav"
  AUDIO="$WORK/mix.wav"
fi
ffmpeg -y -v error -i "$AUDIO" -af "loudnorm=I=-14:TP=-1.5:LRA=11" -ar 44100 -ac 2 "$WORK/final.wav"
MIXED=$([ "$AUDIO" = "$WORK/mix.wav" ] && echo "$MUSIC" || echo none)
AUDIO="$WORK/final.wav"
VF="scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p"
# v2: no static cover prefix. Frame 1 of the Reel IS the cover (hook fully readable from the first frame),
# so reel.mp4 (YouTube/Facebook/Instagram) and reel_tt.mp4 (TikTok) are the same cut.
ffmpeg -y -v error -framerate 30 -i "$WORK/frames/%06d.jpg" -i "$AUDIO" -map 0:v -map 1:a -vf "$VF" \
  -c:v libx264 -preset veryfast -crf 21 -pix_fmt yuv420p -c:a aac -b:a 128k -shortest -movflags +faststart \
  "$OUT/reel_tt.mp4"
cp "$OUT/reel_tt.mp4" "$OUT/reel.mp4"
rm -rf "$WORK"
echo "MUSIC=$MIXED"
echo "REEL_DONE media/$ID/reel.mp4 $(du -h "$OUT/reel.mp4" | cut -f1) | reel_tt.mp4 $(du -h "$OUT/reel_tt.mp4" | cut -f1)"

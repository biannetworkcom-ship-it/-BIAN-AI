#!/usr/bin/env bash
# BIAN motion Reel: media/POST_ID/reel.mp4 (0.8 s cover first) and reel_tt.mp4 (TikTok, motion from frame 1).
# Usage: bash tools/reel.sh POST_ID      (needs media/POST_ID/1.jpg from tools/build.py)
# Background music: music/bg.mp3 if present (set NO_MUSIC=1 to skip). Prints REEL_DONE on success.
set -e
REPO=$(cd "$(dirname "$0")/.." && pwd)
ID="$1"; WORK=/tmp/bian_reel/$ID; mkdir -p "$WORK"
OUT="$REPO/media/$ID"; mkdir -p "$OUT"
NODE_PATH=$(npm root -g) node "$REPO/tools/motion/render.cjs" "$REPO/posts/$ID.json" "$WORK" frames 30
python3 "$REPO/tools/motion/sfx.py" "$WORK/timeline.json" "$WORK/sfx.wav" >/dev/null
AUDIO="$WORK/sfx.wav"
MUS="$REPO/music/bg.mp3"
if [ -s "$MUS" ] && [ "${NO_MUSIC:-0}" != 1 ]; then
  D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$WORK/sfx.wav")
  FO=$(python3 -c "print(max(0.0, $D - 1.8))")
  ffmpeg -y -v error -i "$WORK/sfx.wav" -stream_loop -1 -i "$MUS" -filter_complex \
    "[1:a]atrim=0:$D,asetpts=N/SR/TB,aresample=44100,aformat=channel_layouts=stereo,volume=${MUSIC_VOL:-0.55},afade=t=in:d=0.6,afade=t=out:st=$FO:d=1.8[m];[0:a]aresample=44100,aformat=channel_layouts=stereo,volume=0.7[s];[m][s]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.9[o]" \
    -map "[o]" "$WORK/mix.wav"
  AUDIO="$WORK/mix.wav"
fi
VF="scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p"
COVER="$OUT/1.jpg"
ffmpeg -y -v error -loop 1 -framerate 30 -t 0.8 -i "$COVER" -f lavfi -t 0.8 -i anullsrc=r=44100:cl=stereo \
  -framerate 30 -i "$WORK/frames/%06d.jpg" -i "$AUDIO" \
  -filter_complex "[0:v]$VF[c];[2:v]$VF[v];[3:a]aresample=44100,aformat=channel_layouts=stereo[a];[c][1:a][v][a]concat=n=2:v=1:a=1[ov][oa]" \
  -map "[ov]" -map "[oa]" -c:v libx264 -preset veryfast -crf 23 -pix_fmt yuv420p -c:a aac -b:a 128k -movflags +faststart \
  "$OUT/reel.mp4"
ffmpeg -y -v error -framerate 30 -i "$WORK/frames/%06d.jpg" -i "$AUDIO" -map 0:v -map 1:a -vf "$VF" \
  -c:v libx264 -preset veryfast -crf 23 -pix_fmt yuv420p -c:a aac -b:a 128k -shortest -movflags +faststart \
  "$OUT/reel_tt.mp4"
rm -rf "$WORK"
echo "REEL_DONE media/$ID/reel.mp4 $(du -h "$OUT/reel.mp4" | cut -f1) | reel_tt.mp4 $(du -h "$OUT/reel_tt.mp4" | cut -f1)"

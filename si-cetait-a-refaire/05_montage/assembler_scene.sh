#!/usr/bin/env bash
# Usage : ./assembler_scene.sh S01   -> 06_livrables/S01.mp4
# Concatène 03_plans/S01_P*.mp4, mixe 04_audio/S01_mix.wav s'il existe, incruste S01.fr.srt.
set -euo pipefail
cd "$(dirname "$0")/.."
S="$1"; tmp=$(mktemp -d)
for f in 03_plans/${S}_P*.mp4; do
  ffmpeg -y -loglevel error -i "$f" -vf "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,fps=24" \
    -c:v libx264 -crf 18 -pix_fmt yuv420p -an "$tmp/$(basename "$f")"
  echo "file '$tmp/$(basename "$f")'" >> "$tmp/list.txt"
done
ffmpeg -y -loglevel error -f concat -safe 0 -i "$tmp/list.txt" -c copy "$tmp/video.mp4"
audio=(); [ -f "04_audio/${S}_mix.wav" ] && audio=(-i "04_audio/${S}_mix.wav" -map 0:v -map 1:a -c:a aac -shortest)
ffmpeg -y -loglevel error -i "$tmp/video.mp4" "${audio[@]}" -vf "subtitles=05_montage/${S}.fr.srt" -c:v libx264 -crf 18 "06_livrables/${S}.mp4"
echo "OK -> 06_livrables/${S}.mp4"

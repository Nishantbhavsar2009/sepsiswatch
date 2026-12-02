#!/usr/bin/env bash
# Regenerate presentation media from the LIVE site (gallery PNGs, silent draft video, SRT, captioned video, hero GIF).
# Needs Node with Playwright 1.65+ (Chromium installed) reachable via NODE_PATH, and ffmpeg with libx264.
# Example: NODE_PATH=/path/to/node_modules bash scripts/media/make_media.sh
# media/video/ is git-ignored: the draft video is a pacing guide for the owner and is never uploaded.
set -euo pipefail
cd "$(dirname "$0")/../.."
FF=${FFMPEG:-ffmpeg}; W=$(mktemp -d)
mkdir -p media/gallery media/video
node scripts/media/shots.js https://sepsiswatch.vercel.app/ media/gallery
S=media/gallery/1-replay-alert-before-onset.png
$FF -y -loglevel error -f lavfi -i color=c=0xf8fafc:s=840x840 -i $S -i $S -i $S -filter_complex \
  "[1]crop=780:72:16:12[brand];[2]crop=824:444:275:435[chart];[3]crop=532:244:1113:435[stat];[0][brand]overlay=20:18[a];[a][chart]overlay=8:104[b];[b][stat]overlay=154:566,scale=640:640:flags=lanczos" \
  -frames:v 1 media/gallery/0-thumbnail-1x1.png
node scripts/media/video.js "$W"
V=$(node -p "require('$W/offset.json').video"); OFF=$(node -p "require('$W/offset.json').start_s")
$FF -y -loglevel error -ss "$OFF" -i "$V" -t 130 -vf "scale=1920:1080:flags=lanczos,fps=30,format=yuv420p" -c:v libx264 -preset slow -crf 20 -movflags +faststart -an media/video/draft-demo.mp4
node scripts/media/srt.js VIDEO_SCRIPT.md media/video/draft-demo.srt "$W/cues.json"
(cd "$W" && node "$OLDPWD/scripts/media/caps.js")
node -e "
const c=require('$W/cues.json');let inputs='',f='',prev='0:v';
c.forEach((x,i)=>{inputs+=' -loop 1 -t 130 -i $W/caps/c'+String(i).padStart(2,'0')+'.png';f+='['+prev+']['+(i+1)+':v]overlay=0:0:enable=\'between(t,'+x.start.toFixed(2)+','+x.end.toFixed(2)+')\'[v'+i+'];';prev='v'+i;});
console.log('$FF -y -loglevel error -i media/video/draft-demo.mp4'+inputs+' -filter_complex \"'+f.slice(0,-1)+'\" -map \"['+prev+']\" -c:v libx264 -preset medium -crf 21 -pix_fmt yuv420p -r 30 -t 130 -movflags +faststart -an media/video/draft-demo-captioned.mp4');" > "$W/burn.sh"
bash "$W/burn.sh"
$FF -y -loglevel error -ss 14.5 -t 9 -i media/video/draft-demo.mp4 -vf "fps=10,scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle" media/hero.gif
ls -la media media/gallery media/video

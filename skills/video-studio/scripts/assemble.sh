#!/usr/bin/env bash
# 把多段素材（实拍 + AI 生成片段 + 图片）统一规格后按顺序拼成一条
# 用法: assemble.sh -o 输出.mp4 [-s 1080x1920] [-r 30] [-x 0] 片段1 片段2 ...
#   -s 分辨率，默认 1080x1920（竖屏）；横屏用 1920x1080
#   -r 帧率，默认 30
#   -x 相邻片段淡化转场秒数，默认 0（硬切）
#   -f 适配方式：pad（等比缩放+模糊背景填充，默认）| crop（裁切铺满）
#   片段可以是视频或图片；图片写成 图片路径:秒数（默认 3 秒），会做缓慢推近
# 输出: 拼好的视频；无音轨的片段自动补静音，原声保留
set -euo pipefail

OUT=""; SIZE="1080x1920"; FPS=30; XF=0; FIT="pad"
while getopts "o:s:r:x:f:" opt; do
  case $opt in
    o) OUT=$OPTARG ;; s) SIZE=$OPTARG ;; r) FPS=$OPTARG ;; x) XF=$OPTARG ;; f) FIT=$OPTARG ;;
    *) exit 1 ;;
  esac
done
shift $((OPTIND-1))
[ -n "$OUT" ] && [ $# -ge 1 ] || { sed -n '2,10p' "$0"; exit 1; }

W=${SIZE%x*}; H=${SIZE#*x}
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
ENC=(-c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -r "$FPS" -c:a aac -b:a 192k -ar 48000 -ac 2)

if [ "$FIT" = "crop" ]; then
  VF="scale=${W}:${H}:force_original_aspect_ratio=increase,crop=${W}:${H},setsar=1,fps=${FPS}"
else
  VF="split[a][b];[a]scale=${W}:${H}:force_original_aspect_ratio=increase,crop=${W}:${H},boxblur=20:5[bg];[b]scale=${W}:${H}:force_original_aspect_ratio=decrease[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1,fps=${FPS}"
fi

has_audio() { ffprobe -v error -select_streams a -show_entries stream=index -of csv=p=0 "$1" | grep -q .; }
duration() { ffprobe -v error -show_entries format=duration -of csv=p=0 "$1"; }

i=0; PARTS=()
for item in "$@"; do
  i=$((i+1)); P="$TMP/p$(printf %03d $i).mp4"
  src=$item; secs=3
  if [[ "$item" == *:* && "${item##*:}" =~ ^[0-9.]+$ ]]; then src=${item%:*}; secs=${item##*:}; fi
  [ -f "$src" ] || { echo "找不到文件: $src"; exit 1; }
  case "$(printf %s "$src" | tr '[:upper:]' '[:lower:]')" in
    *.jpg|*.jpeg|*.png|*.webp)
      FR=$(awk -v s="$secs" -v f="$FPS" 'BEGIN{printf "%d", s*f}')
      ffmpeg -loglevel error -y -loop 1 -i "$src" -f lavfi -i anullsrc=r=48000:cl=stereo -t "$secs" \
        -filter_complex "[0:v]scale=${W}*2:${H}*2:force_original_aspect_ratio=increase,crop=${W}*2:${H}*2,zoompan=z='min(zoom+0.0012,1.2)':d=${FR}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=${W}x${H}:fps=${FPS},setsar=1[v]" \
        -map "[v]" -map 1:a "${ENC[@]}" -shortest "$P" ;;
    *)
      if has_audio "$src"; then
        ffmpeg -loglevel error -y -i "$src" -filter_complex "[0:v]${VF}[v]" -map "[v]" -map 0:a:0 "${ENC[@]}" "$P"
      else
        ffmpeg -loglevel error -y -i "$src" -f lavfi -i anullsrc=r=48000:cl=stereo \
          -filter_complex "[0:v]${VF}[v]" -map "[v]" -map 1:a "${ENC[@]}" -shortest "$P"
      fi ;;
  esac
  PARTS+=("$P")
  echo "[$i/$#] $src → $(duration "$P")s"
done

mkdir -p "$(dirname "$OUT")"
if [ "$XF" = "0" ] || [ ${#PARTS[@]} -eq 1 ]; then
  : > "$TMP/list.txt"; for p in "${PARTS[@]}"; do echo "file '$p'" >> "$TMP/list.txt"; done
  ffmpeg -loglevel error -y -f concat -safe 0 -i "$TMP/list.txt" -c copy -movflags +faststart "$OUT"
else
  IN=(); FC=""; off=0; prevv="0:v"; preva="0:a"
  for p in "${PARTS[@]}"; do IN+=(-i "$p"); done
  for ((k=1; k<${#PARTS[@]}; k++)); do
    d=$(duration "${PARTS[$((k-1))]}")
    off=$(awk -v o="$off" -v d="$d" -v x="$XF" 'BEGIN{printf "%.3f", o+d-x}')
    FC+="[${prevv}][${k}:v]xfade=transition=fade:duration=${XF}:offset=${off}[v${k}];"
    FC+="[${preva}][${k}:a]acrossfade=d=${XF}[a${k}];"
    prevv="v${k}"; preva="a${k}"
  done
  ffmpeg -loglevel error -y "${IN[@]}" -filter_complex "${FC%;}" -map "[${prevv}]" -map "[${preva}]" "${ENC[@]}" -movflags +faststart "$OUT"
fi

echo "完成: $OUT  时长 $(duration "$OUT")s  规格 ${W}x${H}@${FPS}fps"

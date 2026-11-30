#!/usr/bin/env bash
# 成片自检。用法: check.sh 成片 [期望分辨率如1080x1920] [期望时长秒]
# 打印规格、音轨、黑场、响度，并在成片旁边的 check/ 里抽 6 张帧图。有不符合的项以非 0 退出。
set -euo pipefail
IN="${1:?用法: check.sh 成片 [期望分辨率如1080x1920] [期望时长秒]}"
WANT="${2:-}"
WANT_DUR="${3:-}"
[ -f "$IN" ] || { echo "文件不存在: $IN"; exit 1; }
command -v ffprobe >/dev/null || { echo "未找到 ffprobe"; exit 1; }

W=$(ffprobe -v error -select_streams v:0 -show_entries stream=width -of csv=p=0 "$IN")
H=$(ffprobe -v error -select_streams v:0 -show_entries stream=height -of csv=p=0 "$IN")
FPS=$(ffprobe -v error -select_streams v:0 -show_entries stream=r_frame_rate -of csv=p=0 "$IN")
DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$IN")
AUDIO=$(ffprobe -v error -select_streams a -show_entries stream=codec_name -of csv=p=0 "$IN" | head -1)
SIZE=$(wc -c < "$IN" | awk '{printf "%.1f MB", $1/1048576}')

echo "文件: $IN"
echo "规格: ${W}x${H}  ${FPS} fps  ${DUR}s  ${SIZE}"
echo "音轨: ${AUDIO:-无}"

FAIL=0
if [ -n "$WANT" ] && [ "$WANT" != "${W}x${H}" ]; then
  echo "不符合: 分辨率是 ${W}x${H}，期望 $WANT"; FAIL=1
fi
if [ -n "$WANT_DUR" ]; then
  awk -v d="$DUR" -v w="$WANT_DUR" 'BEGIN{e=(d-w); if(e<0)e=-e; exit !(e>w*0.1+0.5)}' \
    && { echo "不符合: 时长 ${DUR}s，期望约 ${WANT_DUR}s"; FAIL=1; }
fi
[ -z "$AUDIO" ] && { echo "不符合: 没有音轨"; FAIL=1; }

echo "== 黑场 =="
BLACK=$(ffmpeg -hide_banner -nostats -i "$IN" -vf blackdetect=d=0.3:pic_th=0.98 -f null - 2>&1 | sed -n 's/.*black_start:\([0-9.]*\).*black_end:\([0-9.]*\).*/\1 \2/p' || true)
if [ -n "$BLACK" ]; then echo "$BLACK" | awk '{printf "黑场 %.2f-%.2f 秒\n",$1,$2}'; else echo "未检测到超过 0.3 秒的黑场"; fi

if [ -n "$AUDIO" ]; then
  echo "== 响度 =="
  ffmpeg -hide_banner -nostats -i "$IN" -af ebur128 -f null - 2>&1 | sed -n '/Integrated loudness:/,/LRA high/p' | sed 's/^ *//'
fi

DIR="$(dirname "$IN")/check_$(basename "${IN%.*}")"
mkdir -p "$DIR"
for i in 1 2 3 4 5 6; do
  T=$(awk -v d="$DUR" -v i="$i" 'BEGIN{printf "%.3f", d*i/7}')
  ffmpeg -hide_banner -loglevel error -y -ss "$T" -i "$IN" -frames:v 1 -vf "scale=480:-2" -q:v 3 "$DIR/f$i.jpg"
done
ffmpeg -hide_banner -loglevel error -y -ss 1 -i "$IN" -frames:v 1 -q:v 2 "$(dirname "$IN")/$(basename "${IN%.*}")_cover.jpg" || true
echo "抽帧: $DIR （交付前逐张看：字幕、黑边、脸、手）"
echo "封面: $(dirname "$IN")/$(basename "${IN%.*}")_cover.jpg"

[ "$FAIL" -eq 0 ] && echo "规格检查通过" || echo "规格检查未通过"
exit "$FAIL"

#!/usr/bin/env bash
# 用法: analyze_video.sh <视频文件> [输出目录] [切点阈值，默认0.3]
# 产出: info.json(或 info.txt) 元数据, shots.csv 镜头表, frames/ 每镜头中间帧, contact_sheet.jpg 缩略图总览, loudness.txt 响度
set -euo pipefail

IN="${1:?用法: analyze_video.sh <视频文件> [输出目录] [切点阈值]}"
OUTDIR="${2:-./analysis_$(basename "${IN%.*}")}"
TH="${3:-0.3}"

command -v ffmpeg >/dev/null || { echo "未找到 ffmpeg，请先运行专家包的 scripts/setup_env.sh --check"; exit 1; }
[ -f "$IN" ] || { echo "文件不存在: $IN"; exit 1; }
mkdir -p "$OUTDIR/frames"

if sh -c 'ffprobe -version || exit 1' >/dev/null 2>&1; then
  ffprobe -v error -print_format json -show_format -show_streams "$IN" > "$OUTDIR/info.json"
  DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$IN")
  VINFO=$(ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width,height,r_frame_rate -of csv=p=0 "$IN")
  HAS_AUDIO=$(ffprobe -v error -select_streams a -show_entries stream=index -of csv=p=0 "$IN" | head -1)
else
  echo "(ffprobe 不可用，改用 ffmpeg -i 解析)"
  ffmpeg -hide_banner -i "$IN" 2> "$OUTDIR/info.txt" || true
  DUR=$(sed -n 's/.*Duration: \([0-9:.]*\).*/\1/p' "$OUTDIR/info.txt" | head -1 | awk -F: '{printf "%.3f", $1*3600+$2*60+$3}')
  VINFO=$(grep -m1 'Video:' "$OUTDIR/info.txt" | sed 's/^ *//')
  HAS_AUDIO=$(grep -m1 'Audio:' "$OUTDIR/info.txt" || true)
fi

echo "== 基本信息 =="
echo "文件: $IN"
echo "时长: ${DUR}s"
echo "视频流(编码,宽,高,帧率): $VINFO"
echo "音轨: $([ -n "$HAS_AUDIO" ] && echo 有 || echo 无)"

echo "== 镜头切点检测 (阈值 $TH) =="
CUTS=$(ffmpeg -hide_banner -nostats -i "$IN" -map 0:v:0 -vf "select='gt(scene,$TH)',showinfo" -f null - 2>&1 \
  | sed -n 's/.*pts_time:\([0-9.]*\).*/\1/p')

TIMES=(0)
for t in $CUTS; do TIMES+=("$t"); done
TIMES+=("$DUR")

echo "shot,start,end,duration,frame" > "$OUTDIR/shots.csv"
N=$(( ${#TIMES[@]} - 1 ))
for ((i=0; i<N; i++)); do
  S=${TIMES[$i]}; E=${TIMES[$((i+1))]}
  D=$(awk -v s="$S" -v e="$E" 'BEGIN{printf "%.2f", e-s}')
  awk -v d="$D" 'BEGIN{exit !(d < 0.1)}' && continue
  M=$(awk -v s="$S" -v e="$E" 'BEGIN{printf "%.3f", (s+e)/2}')
  F=$(printf "frames/shot_%03d_%ss.jpg" $((i+1)) "$M")
  ffmpeg -hide_banner -loglevel error -y -ss "$M" -i "$IN" -frames:v 1 -vf "scale=480:-2" -q:v 3 "$OUTDIR/$F"
  printf "%d,%.2f,%.2f,%s,%s\n" $((i+1)) "$S" "$E" "$D" "$F" >> "$OUTDIR/shots.csv"
done

SHOTS=$(( $(wc -l < "$OUTDIR/shots.csv") - 1 ))
AVG=$(awk -v d="$DUR" -v n="$SHOTS" 'BEGIN{printf "%.2f", (n>0)?d/n:0}')
# Git Bash 默认没有 column 命令，在 set -e 下会直接中断脚本
if command -v column >/dev/null 2>&1; then column -s, -t < "$OUTDIR/shots.csv"; else cat "$OUTDIR/shots.csv"; fi
echo "镜头数: $SHOTS，平均镜头时长: ${AVG}s"

COLS=5
ROWS=$(( (SHOTS + COLS - 1) / COLS )); [ "$ROWS" -lt 1 ] && ROWS=1
# Windows 版 ffmpeg 不支持 -pattern_type glob，先拷成连续编号序列再拼缩略图
SEQ="$OUTDIR/.seq"; rm -rf "$SEQ"; mkdir -p "$SEQ"; k=0
for f in "$OUTDIR"/frames/shot_*.jpg; do
  [ -f "$f" ] || continue
  k=$((k+1)); cp "$f" "$SEQ/$(printf %04d $k).jpg"
done
if [ "$k" -gt 0 ] && ffmpeg -hide_banner -loglevel error -y -framerate 1 -i "$SEQ/%04d.jpg" \
  -vf "scale=320:-2,tile=${COLS}x${ROWS}:padding=4:color=white" -frames:v 1 "$OUTDIR/contact_sheet.jpg"; then
  echo "缩略图总览: $OUTDIR/contact_sheet.jpg"
else
  echo "(缩略图总览生成失败，逐张查看 $OUTDIR/frames/)"
fi
rm -rf "$SEQ"

if [ -n "$HAS_AUDIO" ]; then
  echo "== 音频响度 =="
  ffmpeg -hide_banner -nostats -i "$IN" -af ebur128 -f null - 2>&1 | sed -n '/Summary:/,/LRA high/p' | tee "$OUTDIR/loudness.txt"
fi

echo "== 完成，输出目录: $OUTDIR =="

#!/usr/bin/env bash
# 配乐与配音混音：给视频铺 BGM（循环铺满、首尾淡入淡出、有人声时自动压低），可选叠加配音，最后统一响度
# 用法: audio_mix.sh -i 视频 -o 输出.mp4 [-b BGM] [-v 配音音频] [-g BGM音量 0.25] [-k 原声 keep|mute] [-l 目标响度 -14]
#   -b BGM 文件（不给就只做配音/响度处理）
#   -v 配音（如 say/TTS 生成的 wav），从 0 秒开始叠加；要错开时间先用 ffmpeg adelay 处理
#   -k 视频原声：keep 保留（默认）| mute 去掉
#   -l 响度目标 LUFS，短视频平台 -14
# 有人声（原声或配音）时 BGM 自动压低（sidechain ducking）
# 配乐设计与三层音量决策见 ../music-score/references/mix-hierarchy.md；
# 本脚本只做单条 BGM 全局铺满，分段渐强/渐弱/多曲切换按 cue 表在 03_work/build.sh 里处理。
set -euo pipefail

IN=""; OUT=""; BGM=""; VO=""; GAIN=0.25; KEEP=keep; LUFS=-14
while getopts "i:o:b:v:g:k:l:" opt; do
  case $opt in
    i) IN=$OPTARG ;; o) OUT=$OPTARG ;; b) BGM=$OPTARG ;; v) VO=$OPTARG ;;
    g) GAIN=$OPTARG ;; k) KEEP=$OPTARG ;; l) LUFS=$OPTARG ;; *) exit 1 ;;
  esac
done
[ -n "$IN" ] && [ -n "$OUT" ] || { sed -n '2,9p' "$0"; exit 1; }

D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$IN")
FO=$(awk -v d="$D" 'BEGIN{s=d-2; if(s<0)s=0; printf "%.2f", s}')
HAS_A=$(ffprobe -v error -select_streams a -show_entries stream=index -of csv=p=0 "$IN" | head -1)

ARGS=(-i "$IN"); idx=1; VOICE=""; FC=""
if [ "$KEEP" = "keep" ] && [ -n "$HAS_A" ]; then VOICE="[0:a]"; fi
if [ -n "$VO" ]; then
  ARGS+=(-i "$VO"); FC+="[${idx}:a]aresample=48000,aformat=channel_layouts=stereo,apad[vo];"
  if [ -n "$VOICE" ]; then FC+="${VOICE}[vo]amix=inputs=2:duration=first:normalize=0[voice];"; else FC+="[vo]anull[voice];"; fi
  VOICE="[voice]"; idx=$((idx+1))
fi

if [ -n "$BGM" ]; then
  ARGS+=(-stream_loop -1 -i "$BGM")
  FC+="[${idx}:a]aresample=48000,aformat=channel_layouts=stereo,volume=${GAIN},afade=t=in:d=1,afade=t=out:st=${FO}:d=2,atrim=0:${D}[bgm];"
  if [ -n "$VOICE" ]; then
    FC+="${VOICE}asplit[v1][v2];[bgm][v2]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[bd];"
    FC+="[v1][bd]amix=inputs=2:duration=first:normalize=0[mix];"
  else
    FC+="[bgm]anull[mix];"
  fi
elif [ -n "$VOICE" ]; then
  FC+="${VOICE}anull[mix];"
else
  echo "既没有原声、配音，也没有 BGM，无需混音"; exit 1
fi
FC+="[mix]loudnorm=I=${LUFS}:TP=-1.5:LRA=11,atrim=0:${D}[aout]"

ffmpeg -loglevel error -y "${ARGS[@]}" -filter_complex "$FC" -map 0:v -map "[aout]" \
  -c:v copy -c:a aac -b:a 192k -ar 48000 -movflags +faststart "$OUT"
echo "混音完成: $OUT"

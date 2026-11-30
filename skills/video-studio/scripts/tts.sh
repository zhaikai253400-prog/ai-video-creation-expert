#!/usr/bin/env bash
# 临时配音：用于样片试听，正式交付建议换真人或专业配音
# 引擎自动选择：macOS 自带 say（免费、离线）→ 其他系统用 edge-tts（pip install edge-tts，免费、需联网）
# 用法:
#   tts.sh text "要读的文字" 输出.wav [声音] [语速]
#   tts.sh srt 字幕.srt 输出.wav [声音] [语速]      按字幕时间轴逐句配音并对齐，可直接给 audio_mix.sh -v
# 声音: say 默认 Tingting（say -v '?' | grep zh_ 查看）；edge-tts 默认 zh-CN-XiaoxiaoNeural（edge-tts --list-voices 查看）
# 语速: say 为每分钟字数，默认 220；edge-tts 为百分比，如 +10%，默认 +0%。句子比字幕时长长时会自动加速塞进去
# 可用环境变量 TTS_ENGINE=say|edge 强制指定引擎
set -euo pipefail

ENGINE="${TTS_ENGINE:-}"
if [ -z "$ENGINE" ]; then
  if command -v say >/dev/null 2>&1; then ENGINE=say
  elif command -v edge-tts >/dev/null 2>&1; then ENGINE=edge
  else echo "没有可用的配音引擎：macOS 用系统 say；其他系统 pip install edge-tts（需联网）；或请用户提供配音"; exit 1
  fi
fi

MODE=${1:-}; shift || true
if [ "$ENGINE" = say ]; then VOICE=${3:-Tingting}; RATE=${4:-220}
else VOICE=${3:-zh-CN-XiaoxiaoNeural}; RATE=${4:-+0%}; fi
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT

dur() { ffprobe -v error -show_entries format=duration -of csv=p=0 "$1"; }
# synth 文字 输出.wav ：用当前引擎合成并统一转成 48k 双声道 wav
synth() {
  local txt="$1" out="$2"
  if [ "$ENGINE" = say ]; then
    say -v "$VOICE" -r "$RATE" -o "$TMP/raw.aiff" "$txt"
    ffmpeg -loglevel error -y -i "$TMP/raw.aiff" -ar 48000 -ac 2 "$out"
  else
    edge-tts --voice "$VOICE" --rate="$RATE" --text "$txt" --write-media "$TMP/raw.mp3" >/dev/null
    ffmpeg -loglevel error -y -i "$TMP/raw.mp3" -ar 48000 -ac 2 "$out"
  fi
}

case "$MODE" in
  text)
    TXT=${1:?缺少文字}; OUT=${2:?缺少输出}
    synth "$TXT" "$OUT"
    echo "配音完成（$ENGINE）: $OUT  时长 $(dur "$OUT")s"
    ;;
  srt)
    SRT=${1:?缺少字幕}; OUT=${2:?缺少输出}
    # 解析 SRT → 每行: 开始秒|结束秒|文字
    tr -d '\r' < "$SRT" | awk '
      function t(s,  a){ split(s,a,/[:,.]/); return a[1]*3600+a[2]*60+a[3]+a[4]/1000 }
      /-->/ { split($0,p," --> "); st=t(p[1]); en=t(p[2]); txt=""; next }
      /^[0-9]+$/ && txt=="" { next }
      NF==0 { if (txt!="") print st "|" en "|" txt; txt=""; next }
      { txt = (txt=="" ? $0 : txt " " $0) }
      END { if (txt!="") print st "|" en "|" txt }' > "$TMP/lines.txt"
    n=0; INPUTS=(); FC=""
    while IFS='|' read -r st en txt; do
      n=$((n+1)); f="$TMP/l$n.wav"
      synth "$txt" "$f"
      slot=$(awk -v a="$st" -v b="$en" 'BEGIN{printf "%.3f", b-a}')
      len=$(dur "$f")
      tempo=$(awk -v l="$len" -v s="$slot" 'BEGIN{r=(s>0)?l/s:1; if(r<1)r=1; if(r>2)r=2; printf "%.3f", r}')
      ms=$(awk -v a="$st" 'BEGIN{printf "%d", a*1000}')
      INPUTS+=(-i "$f")
      FC+="[$((n-1)):a]aresample=48000,aformat=channel_layouts=stereo,atempo=${tempo},adelay=${ms}|${ms}[s$n];"
      awk -v t="$tempo" 'BEGIN{exit !(t>1.001)}' && echo "第 $n 句比字幕时长长，已加速 ${tempo}x：$txt"
    done < "$TMP/lines.txt"
    [ $n -gt 0 ] || { echo "字幕里没有解析到句子"; exit 1; }
    MIX=""; for ((k=1; k<=n; k++)); do MIX+="[s$k]"; done
    FC+="${MIX}amix=inputs=${n}:duration=longest:normalize=0[out]"
    ffmpeg -loglevel error -y "${INPUTS[@]}" -filter_complex "$FC" -map "[out]" -ar 48000 -ac 2 "$OUT"
    echo "按字幕配音完成（$ENGINE）: $OUT  共 $n 句  时长 $(dur "$OUT")s"
    ;;
  *) sed -n '2,10p' "$0"; exit 1 ;;
esac

#!/usr/bin/env bash
# 送审样片：给无水印成片叠一层滚动文字水印（只生成样片，绝不改成品）
# 用法:
#   rolling_watermark.sh 成片.mp4 "用户提供水印文字" 样片.mp4 [方向] [速度] [字号] [透明度]
#     方向: horizontal（默认，右侧进向左滚）/ vertical（底部进向上滚）/ diagonal（斜向）
#     速度: 每秒像素，默认 0（自动：按片长走完一圈，短片也能看到水印）；字号默认 36；透明度默认 0.55
# 环境变量:
#   FONT      覆盖字体名（默认 macOS PingFang SC / Windows Microsoft YaHei / Linux·WSL Noto Sans CJK SC）
#   FONT_FILE 覆盖字体文件路径（Windows 盘符冒号会自动转义）
# 硬约束:
#   - 水印文字必须由用户原文提供，空文字直接报错；脚本不编造文字
#   - 输出路径不能等于输入路径，避免覆盖无水印成品
#   - 水印只叠在自己生成的样片上，禁止用它遮挡 / 擦除画面里的 AI 标识
# 实现: drawtext 用时间变量 t 驱动 x/y 实现滚动；文字写进临时 textfile，避免原文里的逗号、冒号、引号破坏滤镜
set -euo pipefail

IN=${1:?用法: rolling_watermark.sh 成片.mp4 "水印文字" 样片.mp4 [方向] [速度] [字号] [透明度]}
TEXT=${2:-}
OUT=${3:?缺少样片输出路径}
DIR=${4:-horizontal}
SPEED=${5:-0}
FS=${6:-36}
ALPHA=${7:-0.55}

command -v ffmpeg >/dev/null || { echo "未安装 ffmpeg"; exit 1; }
command -v ffprobe >/dev/null || { echo "未安装 ffprobe"; exit 1; }
[ -f "$IN" ] || { echo "输入文件不存在: $IN"; exit 1; }
[ -n "$TEXT" ] || { echo "水印文字必须用户输入，不能为空"; exit 1; }

abspath() { case "$1" in /*|[A-Za-z]:*) printf '%s' "$1" ;; *) printf '%s/%s' "$PWD" "$1" ;; esac; }
[ "$(abspath "$IN")" != "$(abspath "$OUT")" ] || { echo "输出不能覆盖输入：样片必须另存，成品不可改动"; exit 1; }

DUR_IN=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$IN" | head -1)
VID_W=$(ffprobe -v error -select_streams v:0 -show_entries stream=width -of csv=p=0 "$IN" | head -1)
if [ "$SPEED" = "0" ]; then
  # 自动速度：按片长走完一圈（粗估文字宽 = 字数 × 字号），避免短片里文字还在屏幕外片子就结束了
  CHARS=$(printf '%s' "$TEXT" | wc -m | tr -d ' ')
  SPEED=$(awk -v w="${VID_W:-1280}" -v c="$CHARS" -v f="$FS" -v d="$DUR_IN" 'BEGIN { v=int((w+c*f)/d); if (v<30) v=30; print v }')
fi

case "$DIR" in
  horizontal) X="mod(t*${SPEED}\\,w+tw)-tw"; Y="h-th-40" ;;
  vertical)   X="(w-tw)/2"; Y="mod(t*${SPEED}\\,h+th)-th" ;;
  diagonal)   X="mod(t*${SPEED}\\,w+tw)-tw"; Y="mod(t*${SPEED}*0.6\\,h+th)-th" ;;
  *) echo "方向只能是 horizontal / vertical / diagonal"; exit 1 ;;
esac

default_font_file() {
  case "$(uname -s 2>/dev/null)" in
    Darwin*) printf '/System/Library/Fonts/PingFang.ttc' ;;
    MINGW*|MSYS*|CYGWIN*) printf 'C\:/Windows/Fonts/msyh.ttc' ;;
    *) printf '' ;;
  esac
}
default_font() {
  case "$(uname -s 2>/dev/null)" in
    Darwin*) printf 'PingFang SC' ;;
    MINGW*|MSYS*|CYGWIN*) printf 'Microsoft YaHei' ;;
    *) printf 'Noto Sans CJK SC' ;;
  esac
}

FONT_ARG=""
if [ -n "${FONT_FILE:-}" ]; then
  FF=$(printf '%s' "$FONT_FILE" | sed 's/:/\\:/g')
  FONT_ARG="fontfile=$FF"
else
  FF=$(default_font_file)
  if [ -n "$FF" ] && [ -f "$(printf '%s' "$FF" | sed 's/\\:/:/g')" ]; then
    FONT_ARG="fontfile=$FF"
  else
    FONT_ARG="fontname=${FONT:-$(default_font)}"
  fi
fi

TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
TXT="$TMP/watermark.txt"
printf '%s' "$TEXT" > "$TXT"
# textfile 路径里的冒号（Windows 盘符）要转义
TEXTFILE=$(printf '%s' "$TXT" | sed 's/:/\\:/g')

VF="drawtext=${FONT_ARG}:textfile=${TEXTFILE}:fontsize=${FS}:fontcolor=white@${ALPHA}:box=1:boxcolor=black@0.25:boxborderw=8:x='${X}':y='${Y}'"

ffmpeg -hide_banner -loglevel error -y -i "$IN" -vf "$VF" -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a copy "$OUT"

DUR_OUT=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT" | head -1)
awk -v a="$DUR_IN" -v b="$DUR_OUT" 'BEGIN { if (a+0 > 0 && (b+0) < (a+0)-0.2) exit 1 }' || {
  echo "样片时长异常（输入 ${DUR_IN}s / 输出 ${DUR_OUT}s）"; exit 1;
}
if [ -n "$(ffprobe -v error -select_streams a -show_entries stream=index -of csv=p=0 "$IN" | head -1)" ]; then
  [ -n "$(ffprobe -v error -select_streams a -show_entries stream=index -of csv=p=0 "$OUT" | head -1)" ] || {
    echo "输入有音轨但样片没有：检查 ffmpeg 音频复制"; exit 1;
  }
fi

echo "样片已生成: $OUT"
echo "水印文字: $TEXT ｜ 方向: $DIR ｜ 速度: ${SPEED}px/s ｜ 字号: $FS ｜ 透明度: $ALPHA"
echo "原成品未被修改；样片只供审片，确认后才交付无水印成片。"

#!/usr/bin/env bash
# 字幕：转写 / 烧录
# 用法:
#   subtitle.sh transcribe 视频 [输出.srt] [模型，默认 base]    用 whisper 把人声转成 SRT（转写后必须给用户校对）
#     模型越大越准越慢：base(140MB) < small(460MB) < medium(1.5GB)；首次使用会自动下载
#   subtitle.sh burn 视频 字幕.srt 输出.mp4 [样式]               烧录字幕
#   subtitle.sh lint 字幕.srt|.ass [切点秒,逗号分隔]             烧录前检查：读不完、太长、跨镜头（切点用 assemble.sh 打印的累计时长）
#   subtitle.sh from-storyboard 分镜.md 输出.srt [镜号 如 1-3] [每镜实际秒数，默认按分镜]
#     按分镜每一镜的「对白字幕」生成字幕，每句只落在自己那一镜里；样片只做前几镜时用镜号范围
# 样式: douyin（默认，白字黑边，中下，避开底部互动区）| bottom（白字黑边，贴底）| boxed（白字半透明黑底条）
# 中文字体按系统自动选（macOS PingFang SC / Windows Microsoft YaHei / Linux·WSL Noto Sans CJK SC），可用环境变量 FONT 覆盖；字号用 FS 覆盖（竖屏默认 14，横屏 18）
set -euo pipefail

CMD=${1:-}; shift || true

default_font() {
  case "$(uname -s 2>/dev/null)" in
    Darwin*) echo "PingFang SC" ;;
    MINGW*|MSYS*|CYGWIN*) echo "Microsoft YaHei" ;;
    *) echo "Noto Sans CJK SC" ;;
  esac
}
abspath() { case "$1" in /*|[A-Za-z]:*) printf '%s' "$1" ;; *) printf '%s/%s' "$PWD" "$1" ;; esac; }
# 找可用的 Python 3（Windows 上 python3 可能是应用商店占位程序）
PYBIN=""
for c in python3 python; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 6) else 1)' >/dev/null 2>&1; then PYBIN="$c"; break; fi
done
export PYTHONIOENCODING=utf-8

case "$CMD" in
  transcribe)
    IN=${1:?缺少视频}; OUT=${2:-"${IN%.*}.srt"}; MODEL=${3:-base}
    command -v whisper >/dev/null || { echo "未安装 whisper：pip install -U openai-whisper"; exit 1; }
    TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
    ffmpeg -loglevel error -y -i "$IN" -vn -ac 1 -ar 16000 "$TMP/a.wav"
    whisper "$TMP/a.wav" --model "$MODEL" --language zh --output_format srt --output_dir "$TMP" \
      --initial_prompt "以下是普通话的句子，使用简体中文。" --verbose False >/dev/null
    mv "$TMP/a.srt" "$OUT"
    echo "转写完成: $OUT（请让用户校对错别字、专有名词后再烧录）"
    ;;
  burn)
    IN=${1:?缺少视频}; SRT=${2:?缺少字幕}; OUT=${3:?缺少输出}; STYLE=${4:-douyin}
    FONT=${FONT:-$(default_font)}
    H=$(ffprobe -v error -select_streams v:0 -show_entries stream=height -of csv=p=0 "$IN")
    W=$(ffprobe -v error -select_streams v:0 -show_entries stream=width -of csv=p=0 "$IN")
    # libass 以 PlayResY=288 为基准换算字号和边距；竖屏字号按画面宽度缩放
    if [ "$H" -gt "$W" ]; then FS=${FS:-14}; MV=70; else FS=${FS:-18}; MV=18; fi
    case "$STYLE" in
      douyin) ST="FontName=$FONT,FontSize=$FS,Bold=1,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=1.6,Shadow=0,Alignment=2,MarginV=$MV" ;;
      bottom) ST="FontName=$FONT,FontSize=$FS,Bold=1,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=1.6,Shadow=0,Alignment=2,MarginV=12" ;;
      boxed)  ST="FontName=$FONT,FontSize=$FS,PrimaryColour=&H00FFFFFF,BackColour=&H80000000,BorderStyle=3,Outline=4,Shadow=0,Alignment=2,MarginV=$MV" ;;
      *) echo "未知样式: $STYLE"; exit 1 ;;
    esac
    # subtitles 滤镜对路径里的 : , ' 敏感；Windows 版 ffmpeg 也认不出 Git Bash 的 /tmp 路径。
    # 做法：字幕复制进临时目录，在该目录里用相对文件名调用，输入输出改成绝对路径
    INA=$(abspath "$IN"); OUTA=$(abspath "$OUT")
    TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT; cp "$SRT" "$TMP/s.srt"
    ( cd "$TMP" && ffmpeg -loglevel error -y -i "$INA" -vf "subtitles=s.srt:force_style='$ST'" \
      -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -c:a copy -movflags +faststart "$OUTA" )
    echo "烧录完成: $OUT（样式 $STYLE，字体 $FONT）"
    ;;
  lint)
    SUB=${1:?缺少字幕文件}; CUTS=${2:-}
    [ -n "$PYBIN" ] || { echo "需要 Python 3"; exit 1; }
    "$PYBIN" - "$SUB" "$CUTS" <<'PY'
import re, sys
path, cuts = sys.argv[1], sys.argv[2]
cuts = [float(c) for c in cuts.split(",") if c.strip()]
raw = open(path, encoding="utf-8-sig").read()

def sec(t):
    t = t.replace(",", ".")
    h, m, s = t.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)

items = []
if path.lower().endswith(".ass"):
    for line in raw.splitlines():
        if line.startswith("Dialogue:"):
            f = line.split(",", 9)
            items.append((sec(f[1]), sec(f[2]), re.sub(r"\{[^}]*\}", "", f[9]).replace("\\N", " ")))
else:
    for b in re.split(r"\n\s*\n", raw.strip()):
        m = re.search(r"(\d+:\d+:\d+[,.]\d+)\s*-->\s*(\d+:\d+:\d+[,.]\d+)\s*\n(.*)", b, flags=re.S)
        if m:
            items.append((sec(m.group(1)), sec(m.group(2)), m.group(3).replace("\n", " ")))

bad = 0
for i, (a, b, t) in enumerate(items, 1):
    body = re.sub(r"^[^：:]{1,8}[：:]", "", t)
    n = len(re.sub(r"[，。！？、；：…—\s,.!?;:]", "", body))
    d = b - a
    msgs = []
    if d < 1.2:
        msgs.append(f"只显示 {d:.1f} 秒，至少 1.2 秒")
    if n and n / d > 5:
        msgs.append(f"{n} 字 {d:.1f} 秒，每秒 {n/d:.1f} 字读不完（上限 5）")
    if n > 14:
        msgs.append(f"{n} 字一行放不下（上限 14），拆成两条")
    for c in cuts:
        if a < c - 0.05 and b > c + 0.05:
            msgs.append(f"跨过 {c:g} 秒的镜头切点，字幕要落在说话的那一镜里")
    if msgs:
        bad += 1
        print(f"#{i} {a:.2f}-{b:.2f} {t}")
        for m in msgs:
            print(f"    {m}")
print(f"共 {len(items)} 条，有问题 {bad} 条")
sys.exit(1 if bad else 0)
PY
    ;;
  from-storyboard)
    SB=${1:?缺少分镜}; OUT=${2:?缺少输出 srt}; RANGE=${3:-}; EACH=${4:-}
    [ -n "$PYBIN" ] || { echo "需要 Python 3"; exit 1; }
    "$PYBIN" - "$SB" "$OUT" "$RANGE" "$EACH" <<'PY'
import re, sys
sb, out, rng, each = sys.argv[1:5]
text = open(sb, encoding="utf-8").read()
shots = []
for p in re.split(r"^###\s+", text, flags=re.M)[1:]:
    title = p.splitlines()[0]
    n = re.search(r"镜\s*(\d+)", title)
    t = re.search(r"(\d+(?:\.\d+)?)\s*[-–~]\s*(\d+(?:\.\d+)?)\s*s", title)
    if not (n and t):
        continue
    dl = re.search(r"对白字幕[^：:]*[：:](.*)", p)
    lines = []
    if dl and dl.group(1).strip() not in ("", "无", "—", "-"):
        for s in re.split(r"[／/]", dl.group(1)):
            s = re.sub(r"[（(][^）)]*[）)]", "", s.strip())
            if s:
                lines.append(s)
    shots.append((int(n.group(1)), float(t.group(2)) - float(t.group(1)), lines))

if rng:
    a, _, b = rng.partition("-")
    lo, hi = int(a), int(b or a)
    shots = [s for s in shots if lo <= s[0] <= hi]

def ts(x):
    h = int(x // 3600); m = int(x % 3600 // 60); s = x % 60
    return f"{h:02d}:{m:02d}:{int(s):02d},{int(round((s - int(s)) * 1000)):03d}"

def weight(s):
    return max(len(re.sub(r"^[^：:]{1,8}[：:]|[，。！？、；：…—\s]", "", s)), 2)

cues, start = [], 0.0
for num, dur, lines in shots:
    if each:
        dur = float(each)
    if lines:
        lo, hi = start + 0.15, start + dur - 0.15
        total = sum(weight(s) for s in lines)
        cur = lo
        for s in lines:
            seg = (hi - lo) * weight(s) / total
            cues.append((cur, cur + seg - 0.08, s, num))
            cur += seg
    start += dur

with open(out, "w", encoding="utf-8") as f:
    for i, (a, b, s, num) in enumerate(cues, 1):
        f.write(f"{i}\n{ts(a)} --> {ts(b)}\n{s}\n\n")
print(f"已生成 {out}：{len(shots)} 镜，{len(cues)} 句，总长 {start:g} 秒")
for a, b, s, num in cues:
    print(f"  镜{num}  {a:5.2f}-{b:5.2f}  {s}")
PY
    ;;
  *) sed -n '2,11p' "$0"; exit 1 ;;
esac

#!/usr/bin/env bash
# 跨平台环境自检与依赖安装（macOS / Linux / Git Bash / WSL）
# 用法:
#   bash setup_env.sh --check                       只检测，不安装（默认先跑这个）
#   bash setup_env.sh --check --route plan          按路线检测：plan / generate / local-video / full
#   bash setup_env.sh --yes --route local-video     检测并自动安装缺失项（告知用户后再用）
#   bash setup_env.sh                              检测并逐项询问是否安装（需要交互终端）
# 路线判定见 skills/video-studio/references/dependency-decision.md。
# 不带 --route 时按 full（ffmpeg 必需）处理，保持旧行为兼容。
# 兼容 macOS 自带的 bash 3.2（不使用 ${var,,} 等 bash 4 语法）
set -uo pipefail

say() { printf '%s\n' "$*"; }

MODE="ask"
ROUTE="full"
while [ $# -gt 0 ]; do
  case "$1" in
    --check) MODE="check"; shift ;;
    --yes|-y) MODE="yes"; shift ;;
    --route)
      shift
      R="${1:-}"
      case "$R" in
        plan|generate|local-video|full) ROUTE="$R" ;;
        *) say "未知路线 '${R}'，按 full（ffmpeg 必需）处理" ;;
      esac
      [ $# -gt 0 ] && shift
      ;;
    *) shift ;;
  esac
done
case "$ROUTE" in
  plan|generate) NEED_FFMPEG=0 ;;
  *) NEED_FFMPEG=1 ;;
esac
lower() { printf '%s' "$1" | tr '[:upper:]' '[:lower:]'; }
have() { command -v "$1" >/dev/null 2>&1; }
need_install() {
  [ "$MODE" = "check" ] && { say "  （--check 模式：只报告，不安装）"; return 1; }
  [ "$MODE" = "yes" ] && return 0
  if [ ! -t 0 ]; then say "  非交互环境，跳过安装；确认后用 --yes 重跑"; return 1; fi
  printf '检测到缺少 %s，是否现在安装？[Y/n] ' "$1"
  local ans=""; read -r ans || ans="n"
  ans=$(lower "$ans")
  [ -z "$ans" ] || [ "$ans" = "y" ] || [ "$ans" = "yes" ]
}

# ---------- 识别系统 ----------
OS="unknown"
case "$(uname -s 2>/dev/null)" in
  Darwin*) OS="macos" ;;
  Linux*) if grep -qi microsoft /proc/version 2>/dev/null; then OS="wsl"; else OS="linux"; fi ;;
  MINGW*|MSYS*|CYGWIN*) OS="windows-gitbash" ;;
esac
if [ "$NEED_FFMPEG" = 1 ]; then FF_LABEL="必需"; else FF_LABEL="不需要"; fi
say "== 系统: $OS  模式: $MODE  路线: ${ROUTE}（ffmpeg: ${FF_LABEL}） =="

# ---------- ffmpeg / ffprobe ----------
if have ffmpeg && have ffprobe; then
  say "[OK] ffmpeg: $(ffmpeg -version 2>/dev/null | head -1)"
elif [ "$NEED_FFMPEG" = 0 ]; then
  say "[不需要] ffmpeg / ffprobe（路线 $ROUTE 不依赖本地视频处理；后续要合成/抽帧请重跑 --route local-video 或 full）"
else
  say "[缺失] ffmpeg / ffprobe（必需：路线 $ROUTE 要做本地视频处理）"
  case "$OS" in
    macos)
      if have brew; then need_install "ffmpeg" && brew install ffmpeg
      else
        say "  未找到 Homebrew。请先安装 Homebrew："
        say '  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"'
        say "  然后: brew install ffmpeg"
      fi ;;
    linux|wsl)
      if have apt-get; then need_install "ffmpeg" && sudo apt-get update && sudo apt-get install -y ffmpeg
      elif have dnf; then need_install "ffmpeg" && sudo dnf install -y ffmpeg
      elif have yum; then need_install "ffmpeg" && sudo yum install -y ffmpeg
      else say "  未识别包管理器，请手动安装 ffmpeg 并加入 PATH"; fi ;;
    windows-gitbash)
      if have winget; then need_install "ffmpeg" && winget install --id Gyan.FFmpeg -e --accept-source-agreements --accept-package-agreements
      elif have choco; then need_install "ffmpeg" && choco install ffmpeg -y
      else
        say "  请用 PowerShell 运行本目录的 setup_env.ps1，或手动安装："
        say "  winget install Gyan.FFmpeg；或下载 https://www.gyan.dev/ffmpeg/builds/ 的 essentials 包并把 bin 加入 PATH"
      fi
      say "  提示：Windows 上装完需要重开终端，新的 PATH 才生效" ;;
  esac
fi

# ---------- bash ----------
say "[OK] bash: $(bash --version 2>/dev/null | head -1)"

# ---------- Python 3（storyboard_lint / subtitle lint / from-storyboard 需要）----------
PYBIN=""
for c in python3 python; do
  if have "$c" && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 6) else 1)' >/dev/null 2>&1; then PYBIN="$c"; break; fi
done
if [ -n "$PYBIN" ]; then
  say "[OK] Python: $($PYBIN --version 2>&1)（命令名 ${PYBIN}）"
else
  say "[缺失] Python 3（分镜检查、字幕检查需要）"
  case "$OS" in
    macos) need_install "python3" && { have brew && brew install python || say "  请安装 Xcode Command Line Tools：xcode-select --install"; } ;;
    linux|wsl) if have apt-get; then need_install "python3" && sudo apt-get install -y python3; else say "  请用系统包管理器安装 python3"; fi ;;
    windows-gitbash) if have winget; then need_install "Python 3" && winget install --id Python.Python.3.12 -e --accept-source-agreements --accept-package-agreements; else say "  请从 https://www.python.org/downloads/ 安装，并勾选 Add to PATH"; fi
      say "  注意：Windows 应用商店的 python 占位程序不算已安装" ;;
  esac
fi

# ---------- 可选：whisper / edge-tts ----------
have whisper && say "[OK] whisper（字幕转写）" || say "[可选] whisper 未安装：需要自动转写时 pip install -U openai-whisper，或请用户提供字幕稿"
if [ "$OS" != "macos" ]; then
  have edge-tts && say "[OK] edge-tts（临时配音）" || say "[可选] edge-tts 未安装：需要临时配音时 pip install edge-tts（需联网），或请用户提供配音"
fi

# ---------- 中文字体 ----------
say "== 中文字体（按系统选 fontname） =="
case "$OS" in
  macos)
    [ -f /System/Library/Fonts/PingFang.ttc ] && say "[OK] fontname=PingFang SC" || say "[提示] 未找到苹方，可用系统自带其他中文字体的 fontname" ;;
  windows-gitbash)
    [ -f /c/Windows/Fonts/msyh.ttc ] && say "[OK] fontname=Microsoft YaHei" || say "[提示] 未找到微软雅黑，请确认 C:/Windows/Fonts/msyh.ttc 存在" ;;
  linux|wsl)
    if have fc-list && fc-list :lang=zh family 2>/dev/null | grep -qi 'Noto Sans CJK'; then say "[OK] fontname=Noto Sans CJK SC"
    elif have fc-list && [ -n "$(fc-list :lang=zh family 2>/dev/null | head -1)" ]; then say "[OK] 可用中文字体: $(fc-list :lang=zh family | head -1)"
    else
      say "[缺失] Linux 下没有中文字体，字幕会出方块"
      if have apt-get; then need_install "fonts-noto-cjk" && sudo apt-get install -y fonts-noto-cjk
      elif have dnf; then need_install "google-noto-sans-cjk-fonts" && sudo dnf install -y google-noto-sans-cjk-fonts
      fi
    fi
    [ "$OS" = "wsl" ] && say "  WSL 里的 ffmpeg 看不到 Windows 字体，请用 Noto Sans CJK SC" ;;
esac

# ---------- 复检 ----------
say "== 复检 =="
PY_OK=0
for c in python3 python; do have "$c" && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 6) else 1)' >/dev/null 2>&1 && PY_OK=1 && break; done
FF_OK=0
if have ffmpeg && have ffprobe; then FF_OK=1; fi
if [ "$FF_OK" = 0 ] && [ "$NEED_FFMPEG" = 0 ]; then
  if [ "$PY_OK" = 1 ]; then
    say "[PASS] 路线 $ROUTE 的工具链就绪（不依赖 ffmpeg）；路线升级到要合成/抽帧时须重检"
  else
    say "[PASS-部分] 路线 $ROUTE 就绪但缺 Python 3：分镜/字幕检查脚本不可用"
  fi
elif [ "$FF_OK" = 1 ] && [ "$PY_OK" = 1 ]; then
  say "[PASS] 工具链就绪，可以开工"
elif [ "$FF_OK" = 1 ]; then
  say "[PASS-部分] ffmpeg 就绪，可以剪辑合成；缺 Python 3 时分镜/字幕检查脚本不可用"
else
  say "[FAIL] ffmpeg / ffprobe 未就绪，路线 $ROUTE 不能开工；按上面提示处理后再跑一次"
  exit 1
fi

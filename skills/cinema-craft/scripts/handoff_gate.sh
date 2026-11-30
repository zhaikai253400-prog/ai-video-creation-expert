#!/usr/bin/env bash
# 尾帧 → 首帧「硬性交接门禁」
# 只有 compare 判定 PASS(退出码 0) 才放行；WARN / FAIL / 异常一律阻断。
# 这是流程卡点，不是交付依据：数值 PASS 之后仍必须肉眼看两帧（身份、道具、AI 标识脚本看不见）。

# 用法：
#   handoff_gate.sh <A尾帧> <B首帧> [--mode auto|static|motion] [--json <报告.json>] [--allow-warn]
#
# 参数：
#   --mode         auto(默认，按主体偏移推断) / static / motion
#   --json         把七组数值报告写到指定文件，便于抄进 03_work/frame-handoff.md
#   --allow-warn   仅在明确知道风险时放宽：让 WARN 也放行（默认不放行）
#
# 退出码：0 = 放行；1 = 阻断（非 0 即不许提交下一镜生成）
#
# 依赖：python3 + numpy + Pillow（compare 不需要 ffmpeg；pick 才需要）

set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CHECKER="$SCRIPT_DIR/frame_handoff_check.py"

usage() {
  echo "用法: handoff_gate.sh <A尾帧> <B首帧> [--mode auto|static|motion] [--json <报告.json>] [--allow-warn]" >&2
}

A=""
B=""
MODE="auto"
JSON=""
ALLOW_WARN=0

while [ $# -gt 0 ]; do
  case "$1" in
    --mode)
      [ $# -ge 2 ] || { echo "[GATE] --mode 缺少参数" >&2; usage; exit 1; }
      MODE="$2"; shift 2 ;;
    --json)
      [ $# -ge 2 ] || { echo "[GATE] --json 缺少参数" >&2; usage; exit 1; }
      JSON="$2"; shift 2 ;;
    --allow-warn)
      ALLOW_WARN=1; shift ;;
    -h|--help)
      usage; exit 0 ;;
    -*)
      echo "[GATE] 未知选项: $1" >&2; usage; exit 1 ;;
    *)
      if [ -z "$A" ]; then A="$1"
      elif [ -z "$B" ]; then B="$1"
      else echo "[GATE] 参数过多: $1" >&2; usage; exit 1
      fi
      shift ;;
  esac
done

if [ -z "$A" ] || [ -z "$B" ]; then
  echo "[GATE] 缺少帧路径" >&2
  usage
  exit 1
fi

if [ ! -f "$CHECKER" ]; then
  echo "[GATE] 找不到比对脚本: $CHECKER" >&2
  exit 1
fi

if ! command -v python3 >/dev/null 2>&1; then
  echo "[GATE] 未找到 python3" >&2
  exit 1
fi

case "$MODE" in
  auto|static|motion) ;;
  *) echo "[GATE] --mode 只能是 auto / static / motion" >&2; exit 1 ;;
esac

echo "[GATE] A 尾帧: $A"
echo "[GATE] B 首帧: $B"
echo "[GATE] 判定模式: $MODE"
echo ""

# 分两条写，避免 macOS bash 3.2 在 set -u 下展开空数组报 unbound variable
if [ -n "$JSON" ]; then
  OUT="$(python3 "$CHECKER" compare --a "$A" --b "$B" --mode "$MODE" --json "$JSON" 2>&1)"
else
  OUT="$(python3 "$CHECKER" compare --a "$A" --b "$B" --mode "$MODE" 2>&1)"
fi
CODE=$?
printf '%s\n' "$OUT"
echo ""

case "$CODE" in
  0)
    echo "[GATE] PASS — 放行。仍须肉眼看一眼两帧，再把结论抄进 03_work/frame-handoff.md。"
    exit 0 ;;
  1)
    if [ "$ALLOW_WARN" -eq 1 ]; then
      echo "[GATE] WARN — 已按 --allow-warn 放行（请自行承担风险，建议先调色或微调重出首帧）。"
      exit 0
    fi
    echo "[GATE] WARN — 阻断。单点偏差：先按最小改动处理（统一调色 / 重出首帧），不要直接重生成整镜。"
    exit 1 ;;
  2)
    echo "[GATE] 阻断 — 帧文件缺失或依赖异常（compare 退出码 2）。检查路径与 numpy/Pillow 安装。"
    exit 1 ;;
  4)
    echo "[GATE] FAIL — 阻断。结构或位置真的跳了：重出 B 镜首帧（带 A 尾帧作主参考 + 三段式提示词），不许用转场/模糊掩盖。"
    exit 1 ;;
  *)
    echo "[GATE] 阻断 — 比对脚本返回未知退出码 $CODE，按失败处理。"
    exit 1 ;;
esac

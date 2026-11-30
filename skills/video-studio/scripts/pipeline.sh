#!/usr/bin/env bash
# 流水线状态机（只读）：汇总项目当前阶段、门禁状态、阻断项、下一步。
# 用法: pipeline.sh <项目目录> [status|resume|verify]
#   status  默认，输出人看的状态卡（与 resume-protocol.md 一致）
#   resume  同 status，但额外检查续做必需文件是否齐，缺的列为阻断
#   verify  交付前核验：检查评分卡/交付说明/关键确认文件是否存在且有内容
# 退出码: 0 无阻断；1 有阻断/缺失；2 参数或目录错
# 只读脚本：不创建、不修改、不删除项目里的任何文件。
set -euo pipefail
D="${1:?用法: pipeline.sh <项目目录> [status|resume|verify]}"
MODE="${2:-status}"
[ -d "$D" ] || { echo "目录不存在: $D"; exit 2; }
case "$MODE" in status|resume|verify) ;; *) echo "未知模式: $MODE（可用 status/resume/verify）"; exit 2;; esac

PYBIN=""
for c in python3 python; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys;sys.exit(0 if sys.version_info>=(3,6) else 1)' >/dev/null 2>&1; then PYBIN="$c"; break; fi
done
[ -n "$PYBIN" ] || { echo "需要 Python 3"; exit 2; }
export PYTHONIOENCODING=utf-8

"$PYBIN" - "$D" "$MODE" <<'PY'
import os, re, sys, json
root, mode = sys.argv[1], sys.argv[2]

def read(rel):
    p = os.path.join(root, rel)
    if not os.path.isfile(p):
        return None
    try:
        s = open(p, encoding="utf-8").read()
    except UnicodeDecodeError:
        s = open(p, encoding="utf-8", errors="replace").read()
    return s

def find(prefix):
    """在 03_work 下按前缀找文件（支持 prompts/ 子目录）。"""
    base = os.path.join(root, "03_work")
    hits = []
    for dirpath, _, files in os.walk(base):
        for f in files:
            if f.startswith(prefix):
                hits.append(os.path.relpath(os.path.join(dirpath, f), root))
    return sorted(hits)

def has_content(s):
    if not s:
        return False
    body = re.sub(r"^\s*#.*$", "", s, flags=re.M)
    body = re.sub(r"^\s*[-|>]\s*$", "", body, flags=re.M).strip()
    return len(body) > 20

blocks, warns, lines = [], [], []
def block(msg): blocks.append(msg)
def warn(msg): warns.append(msg)

# 档位与规格
brief = read("brief.md")
plan = read("plan.md")
if not has_content(brief):
    block("缺 brief.md 或内容为空：没有需求单，无法确认档位/规格")
else:
    m = re.search(r"画幅[：:]\s*([^\n]+)", brief)
    lines.append("画幅: %s" % (m.group(1).strip() if m else "未写"))
    m = re.search(r"生成清晰度[：:]\s*(\d+P)", brief, re.I)
    lines.append("清晰度档: %s" % (m.group(1) if m else "未写（须用户选，不许静默480P）"))
    if not m: warn("brief.md 未写生成清晰度档位")

# 进度
prog = read(os.path.join("03_work", "progress.md"))
done, pending = [], []
if prog:
    for line in prog.splitlines():
        if re.search(r"完成|已确认|已生成|PASS", line):
            done.append(line.strip())
        elif re.search(r"待|未完成|失败|重出|作废", line):
            pending.append(line.strip())
    lines.append("进度记录: 已完成 %d 行 / 待办或作废 %d 行" % (len(done), len(pending)))
else:
    if mode in ("resume", "verify"):
        block("缺 03_work/progress.md：续做无法知道做到哪")

# 确认与门禁
conf = read(os.path.join("03_work", "confirmations.md"))
if not has_content(conf):
    if mode in ("resume", "verify"):
        block("缺 03_work/confirmations.md 或内容为空：门禁确认没有留痕")
acc = read(os.path.join("03_work", "shot-acceptance.md"))
if acc and ("全部通过" in acc or "全镜通过" in acc):
    lines.append("全镜门禁: 有通过记录")
else:
    warn("全镜确认门禁未看到「全部通过」：转场/合成前必须逐镜通过")

# 尾帧作废链
hand = read(os.path.join("03_work", "frame-handoff.md"))
if hand:
    voids = re.findall(r"作废|重出|失效", hand)
    lines.append("尾帧交接: 有记录，作废/重出标记 %d 处" % len(voids))
    if voids and mode == "resume":
        warn("交接记录有作废标记，续做时逐条核对，作废的尾帧不许继续用")
else:
    lines.append("尾帧交接: 无记录（无 AI 生成相邻镜时可接受）")

# 节拍
beat = read(os.path.join("03_work", "beat-grid", "beat-grid.md"))
if beat:
    m = re.search(r"BPM[：:]\s*\*{0,2}(\d+(?:\.\d+)?)", beat)
    lines.append("节拍表: 有，BPM %s" % (m.group(1) if m else "未写"))
else:
    lines.append("节拍表: 无（无 BGM 片可接受）")

# 分镜脚本与提示词
shots = find("ep") + find("main.md")
prompts = find("sh")
lines.append("分镜文件: %d；提示词单: %d" % (len(set(shots)), len(prompts)))

# verify 模式的交付核验
if mode == "verify":
    for rel, label in [
        (os.path.join("03_work", "delivery-scorecard.md"), "成片评分卡"),
        (os.path.join("03_work", "delivery-check.md"), "交付自检"),
        (os.path.join("04_output", "delivery-note.md"), "交付说明"),
    ]:
        if not has_content(read(rel)):
            block("缺 %s（%s）或内容为空，不许交付" % (rel, label))
    sc = read(os.path.join("03_work", "delivery-scorecard.md"))
    if sc:
        if re.search(r"FAIL\s*项数[：:]\s*[1-9]", sc):
            block("评分卡有 FAIL 项，不许交付")
        if re.search(r"结论[：:]\s*不交付", sc):
            block("评分卡结论为「不交付」")
        if re.search(r"未做[：:]\s*[^\n]*", sc) and not has_content(read(os.path.join("04_output", "delivery-note.md"))):
            block("评分卡有未做项但交付说明不完整")

print("== 流水线状态: %s ==" % mode)
print("项目: %s" % os.path.abspath(root))
for l in lines:
    print("  " + l)
if warns:
    print("== 警告 %d ==" % len(warns))
    for w in warns: print("  [警告] " + w)
if blocks:
    print("== 阻断 %d ==" % len(blocks))
    for b in blocks: print("  [阻断] " + b)
else:
    print("== 阻断 0 ==")
print("提示: 本脚本只读；门禁规则与修复动作见 resume-protocol.md / delivery-scorecard.md / generation-failure-tree.md")
sys.exit(1 if blocks else 0)
PY

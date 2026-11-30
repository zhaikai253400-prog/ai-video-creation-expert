#!/usr/bin/env bash
# 分镜 / 场景脚本的「时长 → 出点 → 尾帧 → 传给下一镜」硬校验。
# 用法: storyboard_handoff_lint.sh storyboard/ep01.md   （也可传 script.md）
# 每个镜头用「### 镜 N（...）起-止s」或「### 场景 N（...）」做标题，下面写字段行：
#   成片出点：3.5s
#   转场类型：O1 叠化（必须定稿，不能写"后期再说"）
#   转场重叠：0.5s
#   有效出点：3.0s
#   尾帧抽取点：2.7s
#   尾帧文件：s01_sh07_end_v1.png
#   传给下一镜：s01_sh08 首帧主参考
#   生成方式：以镜 07 尾帧 s01_sh07_end_v1.png 为主参考
# 也接受表格式字段「| 成片出点 | 3.5s |」。
# 校验：字段是否填全、数值是否自洽、尾帧文件名与镜号是否一致、
#       传给下一镜是否指向下一镜并带本镜尾帧、下一镜首帧是否引用上一镜尾帧、
#       转场是否定稿（不许"后期再说"）、转场类型与重叠秒数是否匹配（硬切0s / 叠化>0s）。
# 有错误非 0 退出，不许把分镜拿给用户确认。
set -uo pipefail
F="${1:-}"
if [ -z "$F" ]; then
  echo "用法: storyboard_handoff_lint.sh 分镜.md（storyboard/ep01.md 或 script.md）" >&2
  exit 2
fi
if [ ! -f "$F" ]; then echo "文件不存在: $F" >&2; exit 2; fi

PYBIN=""
for c in python3 python; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 6) else 1)' >/dev/null 2>&1; then PYBIN="$c"; break; fi
done
export PYTHONIOENCODING=utf-8
if [ -z "$PYBIN" ]; then echo "需要 Python 3（运行 scripts/setup_env.sh --check 查看安装方法）" >&2; exit 2; fi

"$PYBIN" - "$F" <<'PY'
import re, sys

text = open(sys.argv[1], encoding="utf-8").read()
lines = text.splitlines()

# 按 ### 镜 N / ### 场景 N 切块
blocks = []
cur = None
for line in lines:
    stripped = line.strip()
    m = re.match(r"^#{3,4}\s*(镜|场景)\s*0*(\d+)\b(.*)$", stripped)
    if m:
        cur = {"kind": m.group(1), "num": int(m.group(2)), "title": stripped, "lines": []}
        blocks.append(cur)
        continue
    if cur is not None:
        if re.match(r"^#{1,2}\s", stripped):
            cur = None
            continue
        cur["lines"].append(line)

errors = warns = 0
if not blocks:
    print("== 全局")
    print("  [错误] 未识别到任何『### 镜 N』或『### 场景 N』标题；本校验要求标题式分镜，请改格式后重跑")
    sys.exit(1)

PLACEHOLDER = ("", "__", "—", "-", "待定", "TBD", "待补", "无")


def field(block, keys):
    """字段行或表格式字段，返回第一个匹配的值。"""
    for raw in block["lines"]:
        s = re.sub(r"^[-*+]\s*", "", raw.strip())
        if s.startswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if len(cells) >= 2 and any(k in cells[0] for k in keys):
                return cells[1].strip()
            continue
        m = re.match(r"^(.+?)\s*[：:]\s*(.*)$", s)
        if m and any(k in m.group(1) for k in keys):
            return m.group(2).strip()
    return ""


def first_num(value):
    m = re.search(r"(\d+(?:\.\d+)?)", value or "")
    return float(m.group(1)) if m else None


for i, b in enumerate(blocks):
    n = b["num"]
    is_last = (i == len(blocks) - 1)
    out = field(b, ["成片出点", "出点"])
    trans = field(b, ["转场类型", "转场ID", "转场"])
    overlap = field(b, ["转场重叠", "重叠"])
    effective = field(b, ["有效出点"])
    pick = field(b, ["尾帧抽取点", "抽帧点", "尾帧位置"])
    tail = field(b, ["尾帧文件", "尾帧锚点图"])
    nxt = field(b, ["传给下一镜", "传给下一场景", "传给下一", "交接给"])
    src = field(b, ["生成方式", "首帧来源", "首帧参考"])
    duration = field(b, ["生成时长", "时长"])
    findings = []

    if not is_last:
        # 1. 必填字段（镜 N≥2 默认全要交接，最后一镜除外）
        for label, value in (
            ("成片出点", out), ("转场类型", trans), ("转场重叠", overlap),
            ("有效出点", effective), ("尾帧抽取点", pick),
            ("尾帧文件", tail), ("传给下一镜/场景", nxt),
        ):
            if value in PLACEHOLDER:
                findings.append(("错误", "缺「%s」。分镜阶段就要算清：成片出点 → 转场定稿 → 扣转场重叠 → 有效出点 → 尾帧抽取点 → 传给下一镜" % label))

        # 1b. 转场定稿：不许"待定 / 后期再说"，后期改转场会让尾帧整套作废
        trans_pending = re.search(r"待定|后期|再说|再定|临时|TBD| undecided| TBD", trans or "", re.I)
        if trans_pending:
            findings.append(("错误", f"转场类型写成『{trans}』= 未定稿。转场必须在分镜阶段定，后期临时改转场会使尾帧作废、B 首帧重出（见 post-transition-gate.md §0）"))

        # 1c. 转场类型与重叠秒数匹配：硬切应为 0，叠化/淡化必须 >0
        hard = bool(re.search(r"硬切|直切|cut|硬切|动作匹配|甩镜", trans or "", re.I))
        dissolve = bool(re.search(r"叠化|淡化|淡入淡出|溶解|dissolve|fade|xfade|O1|O\d", trans or "", re.I))
        ov_num = first_num(overlap)
        if hard and ov_num is not None and ov_num > 0:
            findings.append(("警告", f"转场写硬切但重叠 {overlap} > 0；硬切重叠应为 0s，若实为叠化请改转场类型"))
        if dissolve and ov_num is not None and ov_num <= 0:
            findings.append(("错误", f"转场写『{trans}』但重叠 {overlap}；叠化/淡化必须写实际重叠秒数（如 0.5s），否则尾帧会落在观众看不到的重叠区"))

        # 2. 数值自洽
        o, v, e, p = (first_num(x) for x in (out, overlap, effective, pick))
        if None not in (o, v, e, p):
            if v < 0 or o <= 0 or v >= o:
                findings.append(("错误", "成片出点 %gs / 重叠 %gs 不合理：重叠须 ≥0 且小于出点" % (o, v)))
            if abs(e - (o - v)) > 0.06:
                findings.append(("错误", "有效出点 %gs ≠ 成片出点 %gs − 转场重叠 %gs（应为 %.2fs）" % (e, o, v, o - v)))
            offset = e - p
            if not (0.25 <= offset <= 0.70):
                findings.append(("错误", "尾帧抽取点 %gs 距有效出点 %gs 为 %.2fs；应在 0.25–0.70s（默认约 0.30s，渐隐可到 0.6s）" % (p, e, offset)))
        elif not any(x in PLACEHOLDER for x in (out, overlap, effective, pick)):
            findings.append(("错误", "出点 / 重叠 / 有效出点 / 尾帧抽取点里有写不出数字的项，请按秒数填写"))

        # 3. 尾帧文件命名
        m = re.search(r"(\d+)_end(?:_v\d+)?\.png", tail or "", re.I)
        if not m:
            findings.append(("错误", "尾帧文件名应为 sNN_end_vN.png（如 s01_sh07_end_v1.png），收到：%s" % (tail or "空")))
        elif int(m.group(1)) != n:
            findings.append(("错误", "尾帧文件镜号 %s 与本镜镜号 %d 不一致：%s" % (m.group(1), n, tail)))

        # 4. 传给下一镜的指向
        next_num = blocks[i + 1]["num"]
        if not re.search(r"(?<!\d)0*%d(?!\d)" % next_num, nxt or ""):
            findings.append(("错误", "「传给下一镜」没写下一镜编号 %d：%s" % (next_num, nxt or "空")))
        if tail and tail not in (nxt or ""):
            findings.append(("错误", f"「传给下一镜」没带上本镜尾帧文件名 {tail}；应写『镜 {next_num} 首帧主参考（传 {tail}）』"))

    # 5. 镜 N≥2 的首帧来源必须引用上一镜尾帧
    if i > 0:
        prev_tail = field(blocks[i - 1], ["尾帧文件", "尾帧锚点图"])
        if prev_tail and prev_tail not in PLACEHOLDER:
            if prev_tail not in (src or ""):
                findings.append(("错误", "镜 %d 的「生成方式 / 首帧来源」必须写上一镜尾帧 %s 作主参考；收到：%s" % (n, prev_tail, src or "空")))
        else:
            findings.append(("警告", "上一镜没填尾帧文件，无法核对本镜首帧来源"))

    # 6. 成片使用时长不应超过生成时长
    used = re.search(r"成片使用\s*(\d+(?:\.\d+)?)", duration or "")
    gen = first_num(duration)
    if used and gen is not None and float(used.group(1)) > gen + 0.01:
        findings.append(("错误", "成片使用 %ss 超过生成时长 %gs；出点要按成片使用时长算" % (used.group(1), gen)))

    if findings:
        print("\n== %s" % b["title"])
        for level, msg in findings:
            print("  [%s] %s" % (level, msg))
            if level == "错误":
                errors += 1
            else:
                warns += 1

print("\n共 %d 个镜头：错误 %d，警告 %d" % (len(blocks), errors, warns))
sys.exit(1 if errors else 0)
PY
